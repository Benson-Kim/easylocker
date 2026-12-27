import { type TimeFormat, unbroken } from "../../lib/format/values";
import type { PluralKey, Translator } from "../../lib/i18n/translate";

export type Words = Pick<Translator, "t" | "plural" | "language">;

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;

export function momentWords(at: number, format: TimeFormat, { t }: Pick<Words, "t">): string {
  return t("reference.at", { date: format.date(at), time: format.time(at) });
}

/** How long ago, in the largest unit that says something. A clock that runs behind counts as now. */
export function ageWords(at: number, now: number, { t, plural }: Words): string {
  const age = Math.max(0, now - at);
  if (age < MINUTE) return t("staff.age.now");
  const [unit, size]: [PluralKey, number] =
    age < HOUR
      ? ["staff.age.minutes", MINUTE]
      : age < 2 * DAY
        ? ["staff.age.hours", HOUR]
        : ["staff.age.days", DAY];
  return plural(unit, Math.floor(age / size));
}

export function agoWords(at: number, now: number, words: Words): string {
  const age = ageWords(at, now, words);
  return now - at < MINUTE ? age : words.t("staff.ago", { age });
}

/** The first characters of a record's id: enough to tell two apart on one page or on a call. */
export function shortId(id: string): string {
  const plain = id.replace(/-/g, "").slice(0, 8).toUpperCase();
  return unbroken(`${plain.slice(0, 4)} ${plain.slice(4)}`.trim());
}
