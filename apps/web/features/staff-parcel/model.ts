import { momentWords, type Words } from "../../components/staff/words";
import type { TimeFormat } from "../../lib/format/values";
import { describeParty } from "../parcel-detail/model";
import type { ParcelDetails, Handoff } from "../parcel-detail/port";
import { isAboutMovement, problemHref, problemTitle } from "../problems/model";
import type { Problem } from "../problems/port";
import type { CodeRecord, ParcelStory } from "./port";

export const STORY_VIEWS = ["everything", "handoffs", "codes", "problems"] as const;
export type StoryView = (typeof STORY_VIEWS)[number];

export type StoryMark =
  | "unconfirmed"
  | "corrected"
  | "onPaper"
  | "heardLate"
  | "doesNotCount"
  | `code.${CodeRecord["status"]}`;

export interface StoryEvent {
  key: string;
  at: number;
  view: Exclude<StoryView, "everything">;
  title: string;
  lines: string[];
  marks: StoryMark[];
  href: string | null;
  code: CodeRecord | null;
}

const HEARD_LATE = 60 * 60_000;

const movements = {
  COLLECT: "story.move.COLLECT",
  TRANSFER: "story.move.TRANSFER",
  DEPOSIT: "story.move.DEPOSIT",
  HANDOVER: "story.move.HANDOVER",
  PUT_BACK: "story.move.PUT_BACK",
  RETURN: "story.move.RETURN",
  RETURN_HANDOVER: "story.move.RETURN_HANDOVER",
  TAKE_CUSTODY: "story.move.TAKE_CUSTODY",
} as const;

function handoffEvent(one: Handoff, index: number, words: Words, format: TimeFormat): StoryEvent {
  const { t } = words;
  const isLate = one.recordedAt - one.occurredAt > HEARD_LATE;
  return {
    key: `handoff-${index}`,
    at: one.occurredAt,
    view: "handoffs",
    title: t(
      Object.hasOwn(movements, one.movement)
        ? movements[one.movement as keyof typeof movements]
        : "story.move.unknown",
    ),
    lines: [
      t("parcel.handoff", {
        from: describeParty(one.from, words),
        to: describeParty(one.to, words),
      }),
      ...(one.isCorrection ? [t("story.corrected")] : []),
      ...(isLate ? [t("story.heardAt", { when: momentWords(one.recordedAt, format, words) })] : []),
    ],
    marks: [
      ...(one.isUnconfirmed ? (["unconfirmed"] as const) : []),
      ...(one.isCorrection ? (["corrected"] as const) : []),
      ...(one.isOnPaper ? (["onPaper"] as const) : []),
      ...(isLate ? (["heardLate"] as const) : []),
    ],
    href: null,
    code: null,
  };
}

function codeEvent(code: CodeRecord, words: Words, format: TimeFormat): StoryEvent {
  const { t } = words;
  return {
    key: `code-${code.id}`,
    at: code.madeAt,
    view: "codes",
    title: t("story.code.made", { turn: code.turn, purpose: t(`story.code.for.${code.purpose}`) }),
    lines: [
      t("story.code.tries", { count: code.wrongTries, allowed: code.wrongTriesAllowed }),
      t("story.code.until", { when: momentWords(code.worksUntil, format, words) }),
    ],
    marks: [`code.${code.status}`],
    href: null,
    code,
  };
}

const settledWords = {
  accepted: "story.problem.accepted",
  rejected: "story.problem.rejected",
  noted: "story.problem.noted",
  resumed: "problem.settled.resumed",
  sent_back: "problem.settled.sent_back",
  settled: "problem.settled.itself",
} as const;

function problemEvents(problem: Problem, words: Words): StoryEvent[] {
  const about = {
    view: "problems",
    href: problemHref(problem.id),
    code: null,
    lines: [problemTitle(problem, words)],
  } as const;
  const { settled } = problem;
  return [
    {
      ...about,
      lines: [...about.lines],
      key: `problem-${problem.id}`,
      at: problem.raisedAt,
      title: words.t(isAboutMovement(problem) ? "story.problem.raised" : "story.problem.asked"),
      marks: settled || !isAboutMovement(problem) ? [] : ["doesNotCount"],
    },
    ...(settled?.at
      ? [
          {
            ...about,
            lines: [...about.lines],
            key: `settled-${problem.id}`,
            at: settled.at,
            title: words.t(settledWords[settled.ruling ?? "noted"]),
            marks: [],
          },
        ]
      : []),
  ];
}

/**
 * Newest first. Hand-offs keep the order of the chain, whatever a clock or a person said about when
 * they were: a correction is typed to the minute, and often long after. Two things of the same
 * moment keep the order in which they were recorded.
 */
export function storyEvents(story: ParcelStory, words: Words, format: TimeFormat): StoryEvent[] {
  const { parcel, codes, problems } = story;
  const booked: StoryEvent = {
    key: "booked",
    at: parcel.bookedAt,
    view: "handoffs",
    title: words.t("story.booked"),
    lines: [parcel.contents],
    marks: [],
    href: null,
    code: null,
  };
  let latest = parcel.bookedAt;
  const chain = parcel.handoffs.map((one, index) => {
    latest = Math.max(latest, one.occurredAt);
    return { event: handoffEvent(one, index, words, format), place: latest };
  });
  const others = [
    ...[...(codes?.items ?? [])].reverse().map((one) => codeEvent(one, words, format)),
    ...(problems ?? []).flatMap((one) => problemEvents(one, words)),
  ].map((event) => ({ event, place: event.at }));
  return [{ event: booked, place: parcel.bookedAt }, ...chain, ...others]
    .map((one, order) => ({ ...one, order }))
    .sort((a, b) => b.place - a.place || b.order - a.order)
    .map(({ event }) => event);
}

/** Who has it by our record, and since when. The seller until somebody takes it. */
export function holderNow({ handoffs, bookedAt }: ParcelDetails, words: Words) {
  const last = handoffs.at(-1);
  return last
    ? { name: describeParty(last.to, words), since: last.occurredAt }
    : { name: words.t("party.seller"), since: bookedAt };
}

/** The server names the seller only inside the first hand-off. */
export function sellerName({ handoffs }: ParcelDetails): string | null {
  return handoffs.find(({ from }) => from.kind === "SELLER")?.from.organisation ?? null;
}

const LIVE = new Set(["issued", "pushed", "armed"]);
const REPLACEABLE = new Set([...LIVE, "locked", "expired"]);

export const canSendAgain = ({ status, isReplaced }: CodeRecord) => !isReplaced && LIVE.has(status);
export const canReplace = ({ status, isReplaced }: CodeRecord) =>
  !isReplaced && REPLACEABLE.has(status);

/** The codes that somebody may ask about: the newest of each hand-off, unless it was used. */
export const codesNow = ({ codes }: ParcelStory, words: Words, format: TimeFormat) =>
  (codes?.items ?? []).filter(canReplace).map((one) => codeEvent(one, words, format));

const CAN_TAKE_IN = new Set(["RETURNING", "EXPIRED"]);
export const canTakeIn = ({ status }: ParcelDetails) => CAN_TAKE_IN.has(status);
export const isUnsettled = ({ status }: Problem) => status !== "resolved";

/** The server tells that a way back is planned only by the code that it made for the seller. */
export const isGoingBack = ({ parcel, codes }: ParcelStory) =>
  parcel.status === "RETURNING" ||
  (codes?.items ?? []).some(({ purpose, status }) => purpose === "return" && LIVE.has(status));
