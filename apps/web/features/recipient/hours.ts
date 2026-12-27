import { asPeopleSay, closesAtMidnight, isAllDay, type Span } from "../../lib/format/openingHours";
import type { Shop, ShopDay } from "./port";
import { localClock, noonOf, type Words } from "./words";

const DAY_MS = 24 * 60 * 60_000;

/** A moment on the shop's own clock. */
interface At {
  date: string;
  time: string;
}

export interface ShopNow {
  /** What people say of today. Empty when it does not open. Null when nobody knows. */
  today: readonly Span[] | null;
  isOpen: boolean;
  /** When it closes next, on whatever day that is. Null while it stays open as far as is known. */
  closesAt: At | null;
  /** When it opens next. Null when that is not known, or while it is open. */
  opensAt: At | null;
  /** The day it opens next. */
  next: ShopDay | null;
  /** Every day after today, as people say their hours. */
  later: readonly ShopDay[];
}

interface Opening {
  from: At;
  until: At;
}

const dayAfter = (date: string) => localClock(noonOf(date) + DAY_MS).date;
const isBefore = (a: At, b: At) => `${a.date}T${a.time}` < `${b.date}T${b.time}`;
const isSame = (a: At, b: At) => a.date === b.date && a.time === b.time;

/** Without the cuts at midnight, so a shop that never closes is one opening. */
function openings(days: readonly ShopDay[]): Opening[] {
  const found: Opening[] = [];
  for (const { date, hours } of days) {
    for (const span of [...hours].sort((a, b) => (a.opens < b.opens ? -1 : 1))) {
      const from = { date, time: span.opens.slice(0, 5) };
      const until = {
        date: closesAtMidnight(span) ? dayAfter(date) : date,
        time: span.closes.slice(0, 5),
      };
      const before = found.at(-1);
      if (before && isSame(before.until, from)) before.until = until;
      else found.push({ from, until });
    }
  }
  return found;
}

/** Open until the end of the last day that is known, which says only that nobody knows the end. */
function isWithoutEnd({ until }: Opening, sorted: readonly ShopDay[]): boolean {
  const last = sorted.at(-1);
  if (!last || !isSame(until, { date: dayAfter(last.date), time: "00:00" })) return false;
  return last.hours.some(isAllDay);
}

export function shopAt(days: readonly ShopDay[], now: number): ShopNow {
  const clock = localClock(now);
  const sorted = [...days].sort((a, b) => (a.date < b.date ? -1 : 1));
  const all = openings(sorted);
  const current = all.find(({ from, until }) => !isBefore(clock, from) && isBefore(clock, until));
  const following = all.find(({ from }) => isBefore(clock, from));
  const said = asPeopleSay(sorted.map(({ hours }) => hours));
  const asSaid = sorted.map((day, index) => ({ ...day, hours: said[index] ?? [] }));
  const listed = asSaid.find(({ date }) => date === clock.date);
  // After midnight the night before is still what is open now.
  const isFromBefore = current !== undefined && current.from.date < clock.date;
  const lastNight =
    isFromBefore && current.until.date === clock.date && listed
      ? [{ opens: current.from.time, closes: current.until.time }]
      : null;
  return {
    today: listed ? (lastNight ?? listed.hours) : null,
    isOpen: current !== undefined,
    closesAt: current && !isWithoutEnd(current, sorted) ? current.until : null,
    opensAt: current ? null : (following?.from ?? null),
    next: asSaid.find(({ date }) => date === following?.from.date && date !== clock.date) ?? null,
    later: asSaid.filter(({ date }) => date > clock.date),
  };
}

/** The hour, and the day as well when it is neither today nor in the night that follows. */
export function closingWords({ date, time }: At, now: number, words: Words): string {
  const isTonight =
    date === localClock(now).date || (date === localClock(now + DAY_MS).date && time <= "12:00");
  return isTonight
    ? words.hour(time)
    : words.t("moment", { day: words.day(noonOf(date)), time: words.hour(time) });
}

/** The last hour of one day's opening, when it has one. */
export const lastHour = (spans: readonly Span[]) =>
  spans.length === 0 || spans.some(isAllDay) ? null : (spans.at(-1)?.closes ?? null);

export const dayName = (day: ShopDay, words: Words) => words.day(noonOf(day.date));

export const isTomorrow = (day: ShopDay, now: number) => localClock(now + DAY_MS).date === day.date;

export const shopLine = ({ area, landmark }: Shop) => [area, landmark].filter(Boolean).join(". ");
