import type { RecordTransaction } from "./ports";
import type { NewerForm } from "./wire/batch";

/** Every collection and named value the core keeps, in one place. */
export const EVENTS = "events";
export const EVENT_KEYS = "event_keys";
export const GRANTS = "grants";
/** What a device with a lost key signed and the server has not got yet. */
export const LEFT_EVENTS = "left_events";
/** Exact positions of events the server has not got yet. */
export const POSITIONS = "positions";
const STATE = "state";

export type StateName =
  | "log"
  | "head"
  | "anchor"
  | "standing"
  | "codes"
  | "grant_feed"
  | "last_sync"
  | "left_logs"
  | "server_reads";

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

export async function emptyOut(tx: RecordTransaction, collection: string): Promise<void> {
  const keys: string[] = [];
  for await (const { key } of everyRecord(tx, collection)) keys.push(key);
  for (const key of keys) await tx.delete(collection, key);
}

export function removeState(tx: RecordTransaction, name: StateName): Promise<void> {
  return tx.delete(STATE, name);
}

/**
 * Whether the server said in its last answer that it can read this newer form. An earlier server
 * would set it aside for good, so without a word from it the older form is written.
 */
export async function serverReads(tx: RecordTransaction, form: NewerForm): Promise<boolean> {
  const said = await readState<{ readonly forms: readonly string[] }>(tx, "server_reads");
  return said?.forms.includes(form) ?? false;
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
