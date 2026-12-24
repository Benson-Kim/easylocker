import type { RecordTransaction } from "./ports";

/** Every collection and named value the core keeps, in one place. */
export const EVENTS = "events";
export const EVENT_KEYS = "event_keys";
export const GRANTS = "grants";
const STATE = "state";

export type StateName =
  "log" | "head" | "anchor" | "standing" | "codes" | "grant_feed" | "last_sync";

const PAGE = 200;

export async function readState<Value>(
  tx: RecordTransaction,
  name: StateName,
): Promise<Value | null> {
  const stored = await tx.get(STATE, name);
  return stored === null ? null : (JSON.parse(stored) as Value);
}

export function writeState(tx: RecordTransaction, name: StateName, value: object): Promise<void> {
  return tx.put(STATE, name, JSON.stringify(value));
}

/** Pads so that text order is number order for every safe integer. */
export function sequenceKey(sequence: number): string {
  return String(sequence).padStart(16, "0");
}

export async function* everyRecord(tx: RecordTransaction, collection: string) {
  let after: string | undefined;
  for (;;) {
    const page = await tx.list(collection, {
      limit: PAGE,
      ...(after === undefined ? {} : { after }),
    });
    yield* page;
    after = page.at(-1)?.key;
    if (page.length < PAGE) return;
  }
}
