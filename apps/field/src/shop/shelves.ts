import { allIn, type AppRecords, readIn } from "../work/appRecords";
import { isSameDay } from "./closing";

export interface OnShelf {
  readonly parcelId: string;
  readonly shelf: string;
  readonly atMs: number;
  readonly by: string | null;
  /** The key of a step that the server has not confirmed yet. It is sent again with the same one. */
  readonly unsentKey?: string;
}

/** Apart from the others: a parcel that someone has a question about, or that leaves. */
export const EVIDENCE = "EVIDENCE";
export const OUT = "OUT";
/** Taken in and not put anywhere yet. */
export const NO_SHELF = "";

const DAY_MS = 86_400_000;

/** Kept for a day, because a shelf that something left is counted in the evening. */
interface Left extends OnShelf {
  readonly leftAtMs?: number;
}

const LONGEST = 24;
/** Shown until the shop has shelves of its own. */
const FIRST_NAMES = ["A", "B", "C"];

export const shelfName = (typed: string) => typed.trim().replace(/\s+/g, " ").slice(0, LONGEST);

/** Where each parcel stands. What the server has not confirmed is this phone's own word. */
export class Shelves {
  constructor(private readonly records: AppRecords) {}

  async all(): Promise<ReadonlyMap<string, OnShelf>> {
    const kept = await this.records.all<Left>("app_shelves");
    const here = kept.filter(({ leftAtMs }) => leftAtMs === undefined);
    return new Map(here.map((one) => [one.parcelId, one]));
  }

  put(
    parcelIds: readonly string[],
    shelf: string,
    atMs: number,
    by: string | null,
    newKey: () => string,
  ) {
    return this.records.within(async (tx) => {
      for (const parcelId of parcelIds) {
        const place: OnShelf = { parcelId, shelf, atMs, by, unsentKey: newKey() };
        await tx.put("app_shelves", parcelId, JSON.stringify(place));
      }
    });
  }

  /** Not when it was moved again in the meantime: then the newer word is still to be sent. */
  sent(parcelId: string, key: string): Promise<void> {
    return this.records.within(async (tx) => {
      const place = await readIn<Left>(tx, "app_shelves", parcelId);
      if (place?.unsentKey !== key) return;
      await tx.put("app_shelves", parcelId, JSON.stringify({ ...place, unsentKey: undefined }));
    });
  }

  leave(parcelId: string, atMs: number): Promise<void> {
    return this.records.within(async (tx) => {
      for (const { parcelId: id, leftAtMs } of await allIn<Left>(tx, "app_shelves")) {
        if (leftAtMs !== undefined && atMs - leftAtMs > DAY_MS) await tx.delete("app_shelves", id);
      }
      const place = await readIn<Left>(tx, "app_shelves", parcelId);
      if (place === null) return;
      await tx.put("app_shelves", parcelId, JSON.stringify({ ...place, leftAtMs: atMs }));
    });
  }

  /** The shelves that a parcel left on this day. Their number has changed as well. */
  async leftOn(dayMs: number): Promise<readonly string[]> {
    const kept = await this.records.all<Left>("app_shelves");
    return kept
      .filter(({ leftAtMs }) => leftAtMs !== undefined && isSameDay(leftAtMs, dayMs))
      .map(({ shelf }) => shelf);
  }
}

/** The shelves in use, busiest first, then a few to begin with. */
export function shelfChoices(used: Iterable<OnShelf>): readonly string[] {
  const counts = new Map<string, number>();
  for (const { shelf } of used) {
    if (shelf !== EVIDENCE && shelf !== OUT) counts.set(shelf, (counts.get(shelf) ?? 0) + 1);
  }
  const mine = [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  const names = mine.map(([name]) => name);
  return names.length > 0 ? names.slice(0, 8) : FIRST_NAMES;
}
