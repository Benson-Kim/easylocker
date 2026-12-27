import type { VersusRow } from "../../components/staff/Versus";
import { momentWords, shortId, type Words } from "../../components/staff/words";
import type { DetailItem } from "../../components/DetailList";
import type { TimeFormat } from "../../lib/format/values";
import { hasMessage } from "../../lib/i18n/translate";
import { describeParty } from "../parcel-detail/model";
import {
  type DeviceRecord,
  type NamedHolder,
  PROBLEM_KINDS,
  PROBLEM_STATUSES,
  type Problem,
  type ProblemDetails,
  type ProblemFilter,
} from "./port";

/** A refused movement can still be made to count. Everything else only ends with a note. */
const ENDS_WITH_NOTE = new Set([
  "quarantined",
  "unconfirmed",
  "contents_unknown",
  "sequence_gap",
  "missing_events",
]);
export const isAboutMovement = ({ kind }: Pick<Problem, "kind">) => !ENDS_WITH_NOTE.has(kind);
export const isGap = ({ kind }: Pick<Problem, "kind">) => kind === "sequence_gap";

export const problemHref = (id: string) => `/problems/${encodeURIComponent(id)}`;

/** The values come from the address bar, so anything unexpected falls back. */
export function problemFilterFrom(query: { show?: unknown; kind?: unknown }): ProblemFilter {
  return {
    status: PROBLEM_STATUSES.find((one) => one === query.show) ?? "open",
    kind: PROBLEM_KINDS.find((one) => one === query.kind) ?? null,
  };
}

export function problemsHref({ status, kind }: ProblemFilter): string {
  const query = new URLSearchParams();
  if (status !== "open") query.set("show", status);
  if (kind) query.set("kind", kind);
  const text = query.toString();
  return text ? `/problems?${text}` : "/problems";
}

export function problemTitle({ kind, missing }: Pick<Problem, "kind" | "missing">, { t }: Words) {
  if (!missing) return t(`problem.kind.${kind}.title`);
  const { first, last } = missing;
  return first === last
    ? t("problem.gap.single", { first })
    : t("problem.gap.several", { first, last });
}

/** The longest waiting first when the whole list is here. The server only sorts newest first. */
export function inOrder(problems: readonly Problem[], isWhole: boolean): readonly Problem[] {
  return isWhole ? [...problems].sort((a, b) => a.raisedAt - b.raisedAt) : problems;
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
    record.movement ? [{ ...record, movement: record.movement }] : [],
  );
  if (moves.length === 0) return null;
  const { t } = words;
  const counts = parcel?.lastHandoff ?? null;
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
      ...(counts ? [t("problem.side.counts")] : []),
      ...moves.map(({ deviceId }, index) =>
        moves.length === 1
          ? t("problem.side.record")
          : t("problem.side.recordOf", { number: index + 1, device: shortId(deviceId) }),
      ),
    ],
    rows: [
      row(t("problem.row.from"), counts && describeParty(counts.from, words), ({ movement }) =>
        holderName(movement.from, placeNames, words),
      ),
      row(t("problem.row.to"), counts && describeParty(counts.to, words), ({ movement }) =>
        holderName(movement.to, placeNames, words),
      ),
      row(t("problem.row.deviceTime"), counts && at(counts.occurredAt), ({ deviceTime }) =>
        at(deviceTime),
      ),
      row(t("problem.row.heard"), counts && at(counts.recordedAt), ({ receivedAt }) =>
        at(receivedAt),
      ),
    ],
  };
}

export function recordFacts(record: DeviceRecord, words: Words, format: TimeFormat): DetailItem[] {
  const { t } = words;
  const { movement, flags, number, deviceId, deviceTime, receivedAt } = record;
  const marks = flags.map((flag) => {
    const key = `problem.flag.${flag}`;
    return hasMessage(key) ? t(key) : flag;
  });
  return [
    { label: t("problem.fact.device"), value: shortId(deviceId) },
    {
      label: t("problem.fact.number"),
      value: number === null ? t("staff.notKnown") : String(number),
    },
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
