import type { VersusRow } from "../../components/staff/Versus";
import { momentWords, shortId, type Words } from "../../components/staff/words";
import type { DetailItem } from "../../components/DetailList";
import type { TimeFormat } from "../../lib/format/values";
import { hasMessage } from "../../lib/i18n/translate";
import { describeParty } from "../parcel-detail/model";
import {
  type Answer,
  type DeviceRecord,
  type NamedHolder,
  type Objection,
  PROBLEM_KINDS,
  PROBLEM_STATUSES,
  type Problem,
  type ProblemDetails,
  type ProblemFilter,
  type ProblemKind,
  type Ruling,
  WHOSE,
} from "./port";

const REFUSED_MOVEMENTS: ReadonlySet<ProblemKind> = new Set([
  "not_holder",
  "grant_reused",
  "bad_grant",
  "revoked_device",
  "device_not_active",
  "wrong_device",
  "after_terminal",
  "wrong_state",
  "bad_time",
]);
/** The server looks at the code before it looks for any of these. */
const CODE_WAS_RIGHT: ReadonlySet<ProblemKind> = new Set([
  "not_holder",
  "after_terminal",
  "wrong_state",
]);
const TO_ITS_END = new Set(["HANDOVER", "RETURN_HANDOVER"]);

export const isAboutMovement = ({ kind }: Pick<Problem, "kind">) => REFUSED_MOVEMENTS.has(kind);

const ABOUT_NUMBERS: ReadonlySet<ProblemKind> = new Set([
  "number_change_asked",
  "number_change_objected",
  "given_to_earlier_number",
]);
export const isAboutNumber = ({ kind }: Pick<Problem, "kind">) => ABOUT_NUMBERS.has(kind);

/** How this kind can end. None for a kind that this page does not know. */
export function waysToEnd(problem: Pick<Problem, "kind">): readonly Ruling[] {
  if (isAboutMovement(problem)) return ["accepted", "rejected"];
  if (problem.kind === "put_back") return ["resumed", "sent_back"];
  return problem.kind === "unknown" ? [] : ["noted"];
}

/** Without a code that was checked, one person could turn a refusal into a delivery. */
export function needsTwoPeople({ kind, records }: Pick<ProblemDetails, "kind" | "records">) {
  return (
    isAboutMovement({ kind }) &&
    !CODE_WAS_RIGHT.has(kind) &&
    records.some((record) => TO_ITS_END.has(record.kind ?? ""))
  );
}
/** Nobody looks again at what they wrote, agreed to or did themselves. */
export function hadAPart(
  {
    objection,
    wrote,
    ourWord,
    personId,
  }: Pick<ProblemDetails, "objection" | "wrote" | "ourWord" | "personId">,
  isMe: (id: string | null) => boolean,
): boolean {
  if (objection === null) return false;
  if (objection === "seller") return isMe(personId);
  if (objection === "recipient") return (ourWord?.people ?? []).some(({ id }) => isMe(id));
  return isMe(personId) || (wrote?.people ?? []).some(({ id }) => isMe(id));
}
/** What each objection can end with. The server refuses "they were right" until the record says so. */
export const answersTo: Readonly<Record<Objection, readonly Answer[]>> = {
  holder: ["record_found", "seen_there", "found_elsewhere", "our_mistake", "not_found"],
  recipient: ["record_found", "taker_described", "found_elsewhere", "our_mistake", "not_found"],
  seller: ["your_shop_asked", "nobody_asked"],
};
const NEEDS_THE_RECORD: ReadonlySet<Answer> = new Set(["found_elsewhere", "our_mistake"]);
export const needsTheRecord = (answer: Answer) => NEEDS_THE_RECORD.has(answer);

export const isGap = ({ kind }: Pick<Problem, "kind">) => kind === "sequence_gap";

export const problemHref = (id: string) => `/problems/${encodeURIComponent(id)}`;

/** The values come from the address bar, so anything unexpected falls back. */
export function problemFilterFrom(query: {
  show?: unknown;
  kind?: unknown;
  whose?: unknown;
}): ProblemFilter {
  return {
    status: PROBLEM_STATUSES.find((one) => one === query.show) ?? "open",
    kind: PROBLEM_KINDS.find((one) => one === query.kind) ?? null,
    whose: WHOSE.find((one) => one === query.whose) ?? "anyone",
  };
}

export function problemsHref({ status, kind, whose }: ProblemFilter): string {
  const query = new URLSearchParams();
  if (status !== "open") query.set("show", status);
  if (kind) query.set("kind", kind);
  if (whose !== "anyone") query.set("whose", whose);
  const text = query.toString();
  return text ? `/problems?${text}` : "/problems";
}

export function problemTitle(
  {
    kind,
    missing,
    objection,
  }: Pick<Problem, "kind" | "missing"> & Partial<Pick<Problem, "objection">>,
  { t }: Words,
) {
  if (objection) return t(`problem.objection.${objection}.title`);
  if (!missing) return t(`problem.kind.${kind}.title`);
  const { first, last } = missing;
  return first === last
    ? t("problem.gap.single", { first })
    : t("problem.gap.several", { first, last });
}

const holderWords = {
  SELLER: "party.seller",
  RIDER: "party.rider",
  LOCATION: "party.place",
  COMPARTMENT: "destination.locker",
  RECIPIENT: "party.recipient",
  OPERATOR: "party.operator",
} as const;

export function holderName(
  { kind, id }: NamedHolder,
  names: ProblemDetails["placeNames"],
  { t }: Words,
): string {
  const known = names[id];
  if (known) return known;
  const word = Object.hasOwn(holderWords, kind)
    ? t(holderWords[kind as keyof typeof holderWords])
    : t("staff.notKnown");
  return kind === "RECIPIENT" || kind === "OPERATOR" ? word : `${word} (${shortId(id)})`;
}

/** Some problems are about a record that counts, such as goods that were put back. */
const counts = ({ state }: DeviceRecord) => state === "applied";

export interface Compared {
  sides: string[];
  rows: VersusRow[];
}

/** What counts now beside every record that does not agree with it. */
export function comparedSides(
  { records, parcel, placeNames }: ProblemDetails,
  words: Words,
  format: TimeFormat,
): Compared | null {
  const moves = records.flatMap((record) =>
    record.movement && !counts(record) ? [{ ...record, movement: record.movement }] : [],
  );
  if (moves.length === 0) return null;
  const { t } = words;
  const latest = parcel?.lastHandoff ?? null;
  const at = (time: number | null) =>
    time === null ? t("staff.notKnown") : momentWords(time, format, words);
  const row = (
    label: string,
    now: string | null,
    theirs: (one: (typeof moves)[number]) => string,
  ) => ({
    label,
    values: [...(now === null ? [] : [now]), ...moves.map(theirs)],
  });
  return {
    sides: [
      ...(latest ? [t("problem.side.counts")] : []),
      ...moves.map(({ deviceId }, index) =>
        moves.length === 1
          ? t("problem.side.record")
          : t("problem.side.recordOf", { number: index + 1, device: shortId(deviceId) }),
      ),
    ],
    rows: [
      row(t("problem.row.from"), latest && describeParty(latest.from, words), ({ movement }) =>
        holderName(movement.from, placeNames, words),
      ),
      row(t("problem.row.to"), latest && describeParty(latest.to, words), ({ movement }) =>
        holderName(movement.to, placeNames, words),
      ),
      row(t("problem.row.deviceTime"), latest && at(latest.occurredAt), ({ deviceTime }) =>
        at(deviceTime),
      ),
      row(t("problem.row.heard"), latest && at(latest.recordedAt), ({ receivedAt }) =>
        at(receivedAt),
      ),
    ],
  };
}

export function recordFacts(
  record: DeviceRecord,
  words: Words,
  format: TimeFormat,
  placeNames: ProblemDetails["placeNames"] = {},
): DetailItem[] {
  const { t } = words;
  const { movement, flags, number, deviceId, deviceTime, receivedAt } = record;
  const marks = flags.map((flag) => {
    const key = `problem.flag.${flag}`;
    return t(hasMessage(key) ? key : "problem.flag.unknown");
  });
  return [
    { label: t("problem.fact.device"), value: shortId(deviceId) },
    {
      label: t("problem.fact.number"),
      value: number === null ? t("staff.notKnown") : String(number),
    },
    ...(movement && counts(record)
      ? [
          {
            label: t("problem.row.from"),
            value: holderName(movement.from, placeNames, words),
          },
          { label: t("problem.row.to"), value: holderName(movement.to, placeNames, words) },
          { label: t("problem.row.heard"), value: momentWords(receivedAt, format, words) },
        ]
      : []),
    ...(movement
      ? [
          {
            label: t("problem.fact.code"),
            value: t(movement.hasCode ? "problem.fact.code.named" : "problem.fact.code.none"),
          },
          {
            label: t("problem.fact.distance"),
            value:
              movement.distanceM === null
                ? t("problem.fact.notRecorded")
                : t("problem.fact.metres", { count: movement.distanceM }),
          },
          {
            label: t("problem.fact.photo"),
            value: t(movement.photos > 0 ? "problem.fact.photo.some" : "staff.none"),
          },
          ...(movement.paperTime === null
            ? []
            : [
                {
                  label: t("problem.fact.paper"),
                  value: momentWords(movement.paperTime, format, words),
                },
              ]),
        ]
      : [
          {
            label: t("problem.row.deviceTime"),
            value:
              deviceTime === null ? t("staff.notKnown") : momentWords(deviceTime, format, words),
          },
          { label: t("problem.row.heard"), value: momentWords(receivedAt, format, words) },
        ]),
    { label: t("problem.fact.marks"), value: marks.join(". ") || t("staff.none") },
  ];
}

export interface GapView {
  first: number;
  last: number;
  /** At most this many wait behind: the server gives the last number and no count. */
  behind: number;
  hasArrived: boolean;
}

export function gapView({ missing, device }: ProblemDetails): GapView | null {
  if (!missing) return null;
  return {
    ...missing,
    behind: Math.max(0, (device?.lastNumber ?? missing.last) - missing.last),
    hasArrived: device !== null && device.completeThrough >= missing.last,
  };
}
