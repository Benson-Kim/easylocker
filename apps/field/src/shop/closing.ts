const DAY_MS = 86_400_000;
const NAIROBI_MS = 3 * 3_600_000;
const dayOf = (ms: number) => Math.floor((ms + NAIROBI_MS) / DAY_MS);

/** What one shelf should hold, and what has to do with today. */
export interface ShelfToday {
  readonly shelf: string;
  readonly parcelIds: readonly string[];
  /** Something came, went or was moved today. */
  readonly hasMoved: boolean;
  /** A record about one of its parcels was refused, or a parcel was not found before. */
  readonly isInDoubt: boolean;
}

export interface CountRules {
  readonly fullEveryDays: number;
  /** From here on it is asked for on a busy day too. */
  readonly fullAtLatestDays: number;
  /** A day with no more movements than this is quiet. */
  readonly quietMovements: number;
}

/**
 * Counting where something moved finds more than counting everything evenly, and costs a shop
 * minutes that nobody pays. The numbers are a start and wait for the first shops.
 */
export const COUNT_RULES: CountRules = {
  fullEveryDays: 7,
  fullAtLatestDays: 10,
  quietMovements: 5,
};

export interface DayBefore {
  /** Null when the shop has never counted every shelf. */
  readonly lastFullCountMs: number | null;
  readonly firstParcelMs: number | null;
  readonly movementsToday: number;
}

/** A full count is offered once a week, on a quiet day if there is one. */
export function isFullCountDue(
  { lastFullCountMs, firstParcelMs, movementsToday }: DayBefore,
  nowMs: number,
  rules: CountRules = COUNT_RULES,
): boolean {
  const since = lastFullCountMs ?? firstParcelMs;
  if (since === null) return false;
  const days = dayOf(nowMs) - dayOf(since);
  if (days >= rules.fullAtLatestDays) return true;
  return days >= rules.fullEveryDays && movementsToday <= rules.quietMovements;
}

/** The shelves to look at tonight. The rest is left alone. */
export function shelvesToCount(
  shelves: readonly ShelfToday[],
  isFull: boolean,
): readonly ShelfToday[] {
  return isFull ? shelves : shelves.filter(({ hasMoved, isInDoubt }) => hasMoved || isInDoubt);
}

export type ShelfResult = "SAME" | "FEWER" | "MORE";

export function compare(shelf: ShelfToday, counted: number): ShelfResult {
  if (counted === shelf.parcelIds.length) return "SAME";
  return counted < shelf.parcelIds.length ? "FEWER" : "MORE";
}

/**
 * The number can be right and a parcel wrong, so one parcel is looked at by its number. The day
 * chooses which, so that it is not the same one every evening.
 */
export function parcelToLookFor(
  shelves: readonly ShelfToday[],
  nowMs: number,
): { readonly shelf: string; readonly parcelId: string } | null {
  const all = shelves.flatMap(({ shelf, parcelIds }) =>
    [...parcelIds].sort().map((parcelId) => ({ shelf, parcelId })),
  );
  return all[dayOf(nowMs) % Math.max(1, all.length)] ?? null;
}

export const isSameDay = (one: number, other: number) => dayOf(one) === dayOf(other);
