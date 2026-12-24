import type { Language } from "../i18n/translate";

export interface WeekdayHours {
  /** 0 is Monday. */
  weekday: number;
  opens: string;
  closes: string;
}

export interface HoursLine {
  days: string;
  hours: string;
}

const A_MONDAY = Date.UTC(2024, 0, 1);
const DAY = 24 * 60 * 60_000;
const locales: Record<Language, string> = { en: "en-GB", sw: "sw-KE" };

function hoursOf({ opens, closes }: WeekdayHours): string {
  return `${opens.slice(0, 5)}–${closes.slice(0, 5)}`;
}

/** One line for each run of days with the same hours. A day that is not listed is closed. */
export function openingHoursLines(
  weekly: readonly WeekdayHours[],
  language: Language,
): HoursLine[] {
  const names = new Intl.DateTimeFormat(locales[language], { weekday: "long", timeZone: "UTC" });
  const nameOf = (weekday: number) => names.format(A_MONDAY + weekday * DAY);
  const runs: { first: number; last: number; hours: string }[] = [];
  for (const day of [...weekly].sort((a, b) => a.weekday - b.weekday)) {
    const run = runs.at(-1);
    const hours = hoursOf(day);
    if (run && run.hours === hours && run.last + 1 === day.weekday) run.last = day.weekday;
    else runs.push({ first: day.weekday, last: day.weekday, hours });
  }
  return runs.map(({ first, last, hours }) => ({
    days: first === last ? nameOf(first) : `${nameOf(first)} – ${nameOf(last)}`,
    hours,
  }));
}
