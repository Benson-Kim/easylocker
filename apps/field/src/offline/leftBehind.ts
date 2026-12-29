import type { DurableStore, PublicKey, RecordTransaction } from "./ports";
import { everyRecord, LEFT_EVENTS, readState, sequenceKey, writeState } from "./records";
import type { DeviceEvent } from "./wire/deviceEvent";

/** The log of a device whose key is gone. It grows no more, and every event in it is signed. */
export interface LeftLog extends PublicKey {
  readonly deviceId: string;
  readonly lastSequence: number;
  readonly acknowledgedThrough: number;
}

interface LeftLogs {
  readonly logs: readonly LeftLog[];
}

export interface LeftPart {
  readonly leftBy: string;
  readonly events: readonly DeviceEvent[];
}

export async function readLeftLogs(tx: RecordTransaction): Promise<readonly LeftLog[]> {
  return (await readState<LeftLogs>(tx, "left_logs"))?.logs ?? [];
}

const pendingIn = ({ lastSequence, acknowledgedThrough }: LeftLog) =>
  Math.max(0, lastSequence - acknowledgedThrough);

export async function countLeft(tx: RecordTransaction): Promise<number> {
  return (await readLeftLogs(tx)).reduce((sum, log) => sum + pendingIn(log), 0);
}

const keyOf = (deviceId: string, sequence: number) => `${deviceId}/${sequenceKey(sequence)}`;

/** Moves what the server has not got out of the way of the next log, exactly as it is stored. */
export async function setAside(
  tx: RecordTransaction,
  log: LeftLog,
  collection: string,
): Promise<void> {
  if (pendingIn(log) > 0) {
    for await (const { key, value } of everyRecord(tx, collection)) {
      if (Number(key) > log.acknowledgedThrough) {
        await tx.put(LEFT_EVENTS, keyOf(log.deviceId, Number(key)), value);
      }
    }
  }
  const others = (await readLeftLogs(tx)).filter(({ deviceId }) => deviceId !== log.deviceId);
  await writeState(tx, "left_logs", { logs: [...others, log] } satisfies LeftLogs);
}

/** For a list that had not read the old log to its end when the key was lost. */
export async function eventsLeftBy(
  tx: RecordTransaction,
  deviceId: string,
  after: number,
): Promise<readonly DeviceEvent[]> {
  const found: DeviceEvent[] = [];
  for await (const { key, value } of everyRecord(tx, LEFT_EVENTS)) {
    const event = eventIn(value);
    if (event !== null && key.startsWith(`${deviceId}/`) && event.sequence > after) {
      found.push(event);
    }
  }
  return found;
}

/**
 * Hands in what a lost key signed, through the device that took its place. The events prove
 * themselves; the new key only proves that this phone may speak for them.
 */
export class LeftBehind {
  constructor(private readonly store: DurableStore) {}

  /** The oldest part that is still missing on the server, or null when there is none. */
  next(limit: number): Promise<LeftPart | null> {
    return this.store.transaction(async (tx) => {
      const log = (await readLeftLogs(tx)).find((one) => pendingIn(one) > 0);
      if (log === undefined) return null;
      const { deviceId, acknowledgedThrough } = log;
      const events: DeviceEvent[] = [];
      const after = keyOf(deviceId, acknowledgedThrough);
      for (const { key, value } of await tx.list(LEFT_EVENTS, { after, limit })) {
        const event = eventIn(value);
        const isNext = key === keyOf(deviceId, acknowledgedThrough + events.length + 1);
        if (!isNext || event === null) break;
        events.push(event);
      }
      return { leftBy: deviceId, events };
    });
  }

  /** The mark never passes what was sent, and an event goes only after the server has it. */
  accepted({ leftBy, events }: LeftPart, through: number): Promise<boolean> {
    const last = events.at(-1)?.sequence ?? 0;
    return this.store.transaction(async (tx) => {
      const logs = await readLeftLogs(tx);
      const log = logs.find(({ deviceId }) => deviceId === leftBy);
      if (log === undefined) return false;
      const reached = Math.min(through, last);
      if (reached <= log.acknowledgedThrough) return false;
      for (const { sequence } of events) {
        if (sequence <= reached) await tx.delete(LEFT_EVENTS, keyOf(leftBy, sequence));
      }
      const next = logs.map((one) =>
        one === log ? { ...log, acknowledgedThrough: reached } : one,
      );
      await writeState(tx, "left_logs", { logs: next } satisfies LeftLogs);
      return true;
    });
  }
}

function eventIn(stored: string): DeviceEvent | null {
  try {
    return (JSON.parse(stored) as { readonly event?: DeviceEvent }).event ?? null;
  } catch {
    return null;
  }
}
