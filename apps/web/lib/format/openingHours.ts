import { type Language, translatorFor } from "../i18n/translate";

/** From when until when on one day, as the server has it. Closing at `00:00` is the end of that day. */
export interface Span {
  opens: string;
  closes: string;
}

export interface WeekdayHours extends Span {
  /** 0 is Monday. */
  weekday: number;
}

export interface HoursLine {
  days: string;
  hours: string;
}

const A_MONDAY = Date.UTC(2024, 0, 1);
const DAY = 24 * 60 * 60_000;
const locales: Record<Language, string> = { en: "en-GB", sw: "sw-KE" };

const MIDNIGHT = "00:00";
/** Later than this, hours that begin at midnight are a day of their own and not the end of a night. */
const LAST_NIGHT_HOUR = "12:00";

const clock = (time: string) => time.slice(0, 5);
export const closesAtMidnight = ({ closes }: Span) => clock(closes) === MIDNIGHT;
export const isAllDay = (span: Span) => clock(span.opens) === MIDNIGHT && closesAtMidnight(span);

const goesOnInto = (evening: Span | undefined, morning: Span | undefined) =>
  evening !== undefined &&
  morning !== undefined &&
  closesAtMidnight(evening) &&
  !isAllDay(evening) &&
  clock(morning.opens) === MIDNIGHT &&
  !closesAtMidnight(morning) &&
  clock(morning.closes) <= LAST_NIGHT_HOUR;

/**
 * Days that follow each other, as people say their hours. The server cuts a night at midnight:
 * 18:00 to 00:00 and the next day 00:00 to 02:00 are one evening, 18:00 to 02:00.
 */
export function asPeopleSay(
  days: readonly (readonly Span[])[],
  isRound = false,
): readonly (readonly Span[])[] {
  const sorted = days.map((spans) => [...spans].sort((a, b) => (a.opens < b.opens ? -1 : 1)));
  const at = (index: number) =>
    sorted[isRound ? (index + sorted.length) % sorted.length : index] ?? [];
  return sorted.map((spans, index) => {
    const own = goesOnInto(at(index - 1).at(-1), spans[0]) ? spans.slice(1) : spans;
    const [morning] = at(index + 1);
    return own.map((span) =>
      span === spans.at(-1) && morning && goesOnInto(span, morning)
        ? { ...span, closes: morning.closes }
        : span,
    );
  });
}

const WEEK = [0, 1, 2, 3, 4, 5, 6];

/** One line for each run of days with the same hours. A day that is not listed is closed. */
export function openingHoursLines(
  weekly: readonly WeekdayHours[],
  language: Language,
): HoursLine[] {
  const names = new Intl.DateTimeFormat(locales[language], { weekday: "long", timeZone: "UTC" });
  const nameOf = (weekday: number) => names.format(A_MONDAY + weekday * DAY);
  const allDay = translatorFor(language).t("hours.allDay");
  const week = asPeopleSay(
    WEEK.map((weekday) => weekly.filter((one) => one.weekday === weekday)),
    true,
  );
  const runs: { first: number; last: number; hours: string }[] = [];
  week.forEach((spans, weekday) => {
    if (spans.length === 0) return;
    const hours = spans
      .map((span) => (isAllDay(span) ? allDay : `${clock(span.opens)}–${clock(span.closes)}`))
      .join(", ");
    const run = runs.at(-1);
    if (run && run.hours === hours && run.last + 1 === weekday) run.last = weekday;
    else runs.push({ first: weekday, last: weekday, hours });
  });
  return runs.map(({ first, last, hours }) => ({
    days: first === last ? nameOf(first) : `${nameOf(first)} – ${nameOf(last)}`,
    hours,
  }));
}
