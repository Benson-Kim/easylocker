import type { PreparedPhoto } from "../../lib/preparePhoto";
import type { WriteTrouble } from "../../components/WriteProblem";
import type { MutationState } from "../../lib/api/useMutation";
import { formatReference } from "../../lib/format/reference";
import { formatTrackingNumber, type TimeFormat } from "../../lib/format/values";
import type { Translator } from "../../lib/i18n/translate";
import { pages } from "../../lib/navigation/entries";
import type { CaseEntry, CaseParcel, CaseSummary, Photo } from "./port";

type Words = Pick<Translator, "t">;

export interface CaseRow {
  key: string;
  href: string;
  problem: string;
  reference: string;
  parcel: string;
  recipient: string;
  status: string;
  changed: string;
}

export const caseHref = (id: string) => `${pages.cases.path}/${encodeURIComponent(id)}`;

/** The hour alone for today, because the day is then no news. */
export function momentWords(at: number, now: number, { t }: Words, format: TimeFormat): string {
  const time = format.time(at);
  return format.isSameDay(at, now)
    ? t("cases.today", { time })
    : t("reference.at", { date: format.date(at), time });
}

export function caseRow(one: CaseSummary, now: number, words: Words, format: TimeFormat): CaseRow {
  return {
    key: one.id,
    href: caseHref(one.id),
    problem: words.t(`cases.kind.${one.kind}`),
    reference: formatReference(one.reference),
    parcel: formatTrackingNumber(one.parcel.trackingNumber),
    recipient: one.parcel.recipientName,
    status: one.status,
    changed: momentWords(one.changedAt, now, words, format),
  };
}

export interface EntryRow {
  key: string;
  who: string;
  when: string;
  message: string;
  photos: readonly string[];
}

export function entryRow(
  entry: CaseEntry,
  now: number,
  words: Words,
  format: TimeFormat,
): EntryRow {
  const { person, organisation, isOurs } = entry;
  const named = [person, organisation].filter(Boolean).join(", ");
  return {
    key: entry.id,
    who: named || words.t(isOurs ? "cases.you" : "role.support"),
    when: momentWords(entry.at, now, words, format),
    message: entry.message,
    photos: entry.photoNames,
  };
}

export function parcelWords({ recipientName, destination }: CaseParcel, { t }: Words): string {
  return t("cases.parcelTo", { name: recipientName, place: destination });
}

export function photoOf({ file, preview }: PreparedPhoto): Photo {
  const { name, size, lastModified } = file;
  return { name, size, lastModified, file, preview };
}

const FINISHED = new Set(["RESOLVED", "CLOSED"]);
export const isFinished = ({ status }: Pick<CaseSummary, "status">) => FINISHED.has(status);

export function writeTrouble(state: MutationState): WriteTrouble | null {
  if (state.kind !== "failed") return null;
  const { problem, isRefusal } = state.failure;
  if (!isRefusal) return { kind: "unknown" };
  if (problem.code === "stale_version") return { kind: "changed" };
  if (problem.status === 404) return { kind: "gone" };
  if (problem.status === 403) return { kind: "noPermission" };
  if (problem.status === 429) return { kind: "tooMany", until: problem.retryAt };
  return { kind: "broken", reference: problem.reference };
}
