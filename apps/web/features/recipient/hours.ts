import type { Shop, ShopDay } from "./port";
import { localClock, noonOf, type Words } from "./words";

export interface ShopNow {
  today: ShopDay | null;
  isOpen: boolean;
  /** It opens later today. */
  opensLater: boolean;
  /** The next day after today with hours. */
  next: ShopDay | null;
  /** Every day after today. */
  later: readonly ShopDay[];
}

export function shopAt(days: readonly ShopDay[], now: number): ShopNow {
  const { date, time } = localClock(now);
  const today = days.find((day) => day.date === date) ?? null;
  const later = days.filter((day) => day.date > date).sort((a, b) => (a.date < b.date ? -1 : 1));
  const hours = today?.hours ?? null;
  return {
    today,
    isOpen: hours !== null && hours.opens <= time && time < hours.closes,
    opensLater: hours !== null && time < hours.opens,
    next: later.find((day) => day.hours !== null) ?? null,
    later,
  };
}

export const dayName = (day: ShopDay, words: Words) => words.day(noonOf(day.date));

export const isTomorrow = (day: ShopDay, now: number) =>
  localClock(now + 24 * 60 * 60_000).date === day.date;

export const shopLine = ({ area, landmark }: Shop) => [area, landmark].filter(Boolean).join(". ");
