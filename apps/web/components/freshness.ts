import type { PluralKey } from "../lib/i18n/translate";

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;

export type Freshness =
  { kind: "fresh" } | { kind: "stale"; age: { message: PluralKey; count: number } };

function describeAge(age: number): { message: PluralKey; count: number } {
  if (age >= DAY) return { message: "asOf.ageDays", count: Math.floor(age / DAY) };
  if (age >= HOUR) return { message: "asOf.ageHours", count: Math.floor(age / HOUR) };
  return { message: "asOf.ageMinutes", count: Math.max(1, Math.floor(age / MINUTE)) };
}

/** A time ahead of this device's clock counts as fresh: the server's time is the trusted one. */
export function freshness({
  at,
  now,
  staleAfter,
}: {
  at: number;
  now: number;
  staleAfter: number | undefined;
}): Freshness {
  const age = now - at;
  if (staleAfter === undefined || age <= staleAfter) return { kind: "fresh" };
  return { kind: "stale", age: describeAge(age) };
}
