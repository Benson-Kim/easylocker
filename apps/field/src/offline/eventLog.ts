import { ALGORITHMS, isPublicKeyText } from "./crypto";
import { OfflineError } from "./errors";
import type {
  Clock,
  DurableStore,
  PublicKey,
  RandomSource,
  RecordTransaction,
  Signer,
} from "./ports";
import { asStored, forgetEverySpot, keepSpot, readSpot, takeApart } from "./positions";
import { countLeft, setAside } from "./leftBehind";
import {
  emptyOut,
  EVENT_KEYS,
  EVENTS,
  everyRecord,
  GRANTS,
  readState,
  removeState,
  sequenceKey,
  serverReads,
  writeState,
} from "./records";
import { signedProperly } from "./signing";
import { NEW_STANDING, readStanding, requireMayRecord, writeStanding } from "./standing";
import { canonicalJson, digest, type JsonObject } from "./wire/envelope";
import {
  type DeviceEvent,
  type EventBody,
  eventHash,
  GENESIS_HASH,
  isEventSignedBy,
  parseEvent,
  signEvent,
} from "./wire/deviceEvent";
import { SIGNS_HASH } from "./wire/payloads";

const STORED_EVENT_DOMAIN = "easylocker-field/stored-event/v1";

export interface EventDraft {
  readonly kind: string;
  readonly payload: JsonObject;
  readonly idempotencyKey: string;
}

export type Damage =
  | "LOG_MISSING"
  | "WRONG_DEVICE"
  | "WRONG_KEY"
  | "EVENT_ALTERED"
  | "EVENT_MISSING"
  | "LAST_EVENTS_MISSING";

export type LogHealth =
  | { readonly state: "SOUND"; readonly repaired: boolean }
  | { readonly state: "DAMAGED"; readonly damage: Damage; readonly sequence: number | null };

export interface Retention {
  /** Acknowledged events that always stay. */
  readonly minKept: number;
  readonly maxKept: number;
  readonly maxAgeMs: number;
}

export interface QueueState {
  readonly lastSequence: number;
  readonly pendingCount: number;
  readonly oldestPendingAtMs: number | null;
  readonly latestEventAtMs: number;
  /** The server asked for events this device has already deleted. */
  readonly serverMissesDeletedEvents: boolean;
}

export interface LogIdentity {
  readonly deviceId: string;
  readonly publicKey: string;
}

interface Link {
  readonly sequence: number;
  readonly hash: string;
}

interface Head extends Link {
  readonly latestOccurredAtMs: number;
}

const START: Head = { sequence: 0, hash: GENESIS_HASH, latestOccurredAtMs: 0 };
const REMOVALS_PER_RUN = 500;

function storedForm(event: DeviceEvent): string {
  return JSON.stringify({ event, checksum: digest(STORED_EVENT_DOMAIN, event) });
}

function readStored(value: string): DeviceEvent | null {
  try {
    const { event, checksum } = JSON.parse(value) as { event: unknown; checksum: unknown };
    const parsed = parseEvent(event);
    return parsed !== null && checksum === digest(STORED_EVENT_DOMAIN, parsed) ? parsed : null;
  } catch {
    return null;
  }
}

async function readHead(tx: RecordTransaction): Promise<Head> {
  return (await readState<Head>(tx, "head")) ?? START;
}

/** The last event that retention deleted. The rest of the chain hangs from its hash. */
async function readAnchor(tx: RecordTransaction): Promise<Link> {
  return (await readState<Link>(tx, "anchor")) ?? START;
}

function isSameRecord(event: DeviceEvent, draft: EventDraft): boolean {
  return event.kind === draft.kind && canonicalJson(event.payload) === canonicalJson(draft.payload);
}

export interface EventLogOptions {
  readonly deviceId: string;
  readonly signer: Signer;
  readonly store: DurableStore;
  readonly clock: Clock;
  readonly random: RandomSource;
}

/** Exactly how many hand-overs the caller accepts to lose. */
export interface Discard {
  readonly unsentEvents: number;
}

export const DISCARD_NOTHING: Discard = { unsentEvents: 0 };

/** Everything the server has not got, of this device and of those whose key was lost here. */
export async function countUnsent(tx: RecordTransaction): Promise<number> {
  return (await readQueue(tx)).pendingCount + (await countLeft(tx));
}

export async function requireDiscardable(tx: RecordTransaction, discard: Discard): Promise<void> {
  const unsent = await countUnsent(tx);
  if (unsent !== discard.unsentEvents) {
    throw new OfflineError("UNSENT_EVENTS", `${unsent} events are not on the server yet`);
  }
}

/** Whose events the store holds, or null when no log was ever made here. */
export async function readLogOwner(
  tx: RecordTransaction,
): Promise<{ readonly deviceId: string; readonly key: PublicKey } | null> {
  const identity = await readState<LogIdentity>(tx, "log");
  const alg = ALGORITHMS.find((name) => isPublicKeyText(name, identity?.publicKey ?? ""));
  if (identity === null || alg === undefined) return null;
  return { deviceId: identity.deviceId, key: { alg, publicKey: identity.publicKey } };
}

/**
 * The empty log of a newly paired device. Creating it again for the same device does nothing. What
 * an earlier device could not send is set aside in the same step, and which codes were used here
 * stays known.
 */
export async function createLog(tx: RecordTransaction, identity: LogIdentity): Promise<void> {
  const existing = await readState<LogIdentity>(tx, "log");
  if (existing?.deviceId === identity.deviceId && existing.publicKey === identity.publicKey) return;
  const old = await readLogOwner(tx);
  if (old !== null) {
    const { acknowledgedThrough } = await readStanding(tx);
    const { lastSequence } = await readQueue(tx);
    const log = { deviceId: old.deviceId, ...old.key, lastSequence, acknowledgedThrough };
    await setAside(tx, log, EVENTS);
  }
  for (const collection of [EVENTS, EVENT_KEYS, GRANTS]) await emptyOut(tx, collection);
  await forgetEverySpot(tx);
  for (const name of ["anchor", "grant_feed", "last_sync"] as const) await removeState(tx, name);
  await writeState(tx, "log", identity);
  await writeState(tx, "head", START);
  await writeStanding(tx, NEW_STANDING);
}

/** Numbers only; it does not check the events. */
export async function readQueue(tx: RecordTransaction): Promise<QueueState> {
  const [head, anchor] = [await readHead(tx), await readAnchor(tx)];
  const { acknowledgedThrough } = await readStanding(tx);
  const from = Math.max(acknowledgedThrough, anchor.sequence);
  const pendingCount = Math.max(0, head.sequence - from);
  const oldest = pendingCount > 0 ? await tx.get(EVENTS, sequenceKey(from + 1)) : null;
  return {
    lastSequence: head.sequence,
    pendingCount,
    oldestPendingAtMs: oldest === null ? null : (readStored(oldest)?.occurred_at_ms ?? null),
    latestEventAtMs: head.latestOccurredAtMs,
    serverMissesDeletedEvents: acknowledgedThrough < anchor.sequence,
  };
}

export interface KeptEvent {
  readonly event: DeviceEvent;
  readonly isSent: boolean;
}

/** One device's signed chain. An event exists once `append` resolves. */
export class EventLog {
  private constructor(
    private readonly options: EventLogOptions,
    readonly health: LogHealth,
  ) {}

  /** Checks everything stored, repairs what is safe to repair and marks the rest as damaged. */
  static async open(options: EventLogOptions): Promise<EventLog> {
    const health = await options.store.transaction((tx) => inspect(tx, options));
    return new EventLog(options, health);
  }

  get deviceId(): string {
    return this.options.deviceId;
  }

  append(draft: EventDraft): Promise<DeviceEvent> {
    return this.options.store.transaction((tx) => this.appendWithin(tx, draft));
  }

  /** The event is stored when the caller's transaction is. */
  async appendWithin(tx: RecordTransaction, draft: EventDraft): Promise<DeviceEvent> {
    this.requireSound();
    const existing = await this.findByKey(tx, draft.idempotencyKey);
    if (existing !== null) {
      const spot = await readSpot(tx, existing.sequence);
      const payload = asStored(draft.payload, existing.payload, spot);
      if (isSameRecord(existing, { ...draft, payload })) return existing;
      throw new OfflineError("KEY_REUSED", "this idempotency key belongs to another record");
    }
    await requireMayRecord(tx);
    const head = await readHead(tx);
    const { payload, spot } = (await serverReads(tx, SIGNS_HASH))
      ? takeApart(draft.payload, this.options.random)
      : { payload: draft.payload, spot: null };
    const event = await this.nextEvent(head, { ...draft, payload });
    const key = sequenceKey(event.sequence);
    await tx.insert(EVENTS, key, storedForm(event));
    await tx.insert(EVENT_KEYS, event.idempotency_key, key);
    if (spot !== null) await keepSpot(tx, event.sequence, spot);
    await writeState(tx, "head", {
      sequence: event.sequence,
      hash: eventHash(event),
      latestOccurredAtMs: Math.max(head.latestOccurredAtMs, event.occurred_at_ms),
    } satisfies Head);
    return event;
  }

  async findByKey(tx: RecordTransaction, idempotencyKey: string): Promise<DeviceEvent | null> {
    const key = await tx.get(EVENT_KEYS, idempotencyKey);
    if (key === null) return null;
    const stored = await tx.get(EVENTS, key);
    const event = stored === null ? null : readStored(stored);
    if (event === null) throw new OfflineError("LOG_DAMAGED", "a stored event cannot be read");
    return event;
  }

  /** The oldest unacknowledged events, in order, stopping before the first damaged one. */
  unacknowledged(limit: number): Promise<readonly DeviceEvent[]> {
    return this.options.store.transaction((tx) => this.unacknowledgedWithin(tx, limit));
  }

  async unacknowledgedWithin(
    tx: RecordTransaction,
    limit: number,
  ): Promise<readonly DeviceEvent[]> {
    const { acknowledgedThrough } = await readStanding(tx);
    const anchor = await readAnchor(tx);
    let sequence = Math.max(acknowledgedThrough, anchor.sequence);
    const events: DeviceEvent[] = [];
    for (const record of await tx.list(EVENTS, { after: sequenceKey(sequence), limit })) {
      const event = readStored(record.value);
      if (event?.sequence !== sequence + 1 || event.device_id !== this.options.deviceId) break;
      events.push(event);
      sequence += 1;
    }
    return events;
  }

  /** Events after the given number, oldest first, with whether the server holds each one. */
  after(sequence: number, limit: number): Promise<readonly KeptEvent[]> {
    return this.options.store.transaction(async (tx) => {
      const { acknowledgedThrough } = await readStanding(tx);
      const kept: KeptEvent[] = [];
      for (const record of await tx.list(EVENTS, { after: sequenceKey(sequence), limit })) {
        const event = readStored(record.value);
        if (event === null) break;
        kept.push({ event, isSent: event.sequence <= acknowledgedThrough });
      }
      return kept;
    });
  }

  /**
   * Delete old acknowledged events, oldest first. Without a server time the age rule is skipped,
   * because the device clock may be wrong.
   */
  forget(retention: Retention, serverTimeMs: number | null): Promise<void> {
    return this.options.store.transaction(async (tx) => {
      if (this.health.state === "DAMAGED") return;
      const { acknowledgedThrough } = await readStanding(tx);
      const [head, anchor] = [await readHead(tx), await readAnchor(tx)];
      const lastRemovable = Math.min(acknowledgedThrough, head.sequence - retention.minKept);
      const tooMany = head.sequence - retention.maxKept;
      const tooOld = serverTimeMs === null ? 0 : serverTimeMs - retention.maxAgeMs;
      let last: Link | null = null;
      const oldest = { after: sequenceKey(anchor.sequence), limit: REMOVALS_PER_RUN };
      for (const record of await tx.list(EVENTS, oldest)) {
        const event = readStored(record.value);
        if (event === null || event.sequence > lastRemovable) break;
        if (event.sequence > tooMany && event.occurred_at_ms >= tooOld) break;
        await tx.delete(EVENTS, record.key);
        await tx.delete(EVENT_KEYS, event.idempotency_key);
        last = { sequence: event.sequence, hash: eventHash(event) };
      }
      if (last !== null) await writeState(tx, "anchor", last);
    });
  }

  private requireSound(): void {
    if (this.health.state === "DAMAGED") {
      throw new OfflineError("LOG_DAMAGED", "the event log on this device is damaged");
    }
  }

  private async nextEvent(head: Head, draft: EventDraft): Promise<DeviceEvent> {
    const { deviceId, signer, clock } = this.options;
    const occurredAtMs = clock.nowMs();
    if (!Number.isSafeInteger(occurredAtMs) || occurredAtMs < 0) {
      throw new OfflineError("BAD_TIME", "the clock of this device is not usable");
    }
    const body: EventBody = {
      device_id: deviceId,
      sequence: head.sequence + 1,
      kind: draft.kind,
      payload: JSON.parse(canonicalJson(draft.payload)) as JsonObject,
      occurred_at_ms: occurredAtMs,
      idempotency_key: draft.idempotencyKey,
      prev_hash: head.hash,
    };
    return signedProperly(
      () => signEvent(body, signer),
      (event) => parseEvent(event) !== null && isEventSignedBy(event, signer),
    );
  }
}

function damaged(damage: Damage, sequence: number | null = null): LogHealth {
  return { state: "DAMAGED", damage, sequence };
}

async function inspect(tx: RecordTransaction, options: EventLogOptions): Promise<LogHealth> {
  const { deviceId, signer } = options;
  const identity = await readState<LogIdentity>(tx, "log");
  if (identity === null) return damaged("LOG_MISSING");
  if (identity.deviceId !== deviceId) return damaged("WRONG_DEVICE");
  if (identity.publicKey !== signer.publicKey) return damaged("WRONG_KEY");

  const head = await readHead(tx);
  const { acknowledgedThrough } = await readStanding(tx);
  let tail: Head = { ...(await readAnchor(tx)), latestOccurredAtMs: 0 };
  let hashAtHead = tail.sequence === head.sequence ? tail.hash : null;
  const keys = new Map<string, string>();

  for await (const record of everyRecord(tx, EVENTS)) {
    const sequence = tail.sequence + 1;
    if (record.key !== sequenceKey(sequence)) return damaged("EVENT_MISSING", sequence);
    const event = readStored(record.value);
    const fits =
      event !== null &&
      event.device_id === deviceId &&
      event.sequence === sequence &&
      event.prev_hash === tail.hash;
    const isNewToHead = sequence >= head.sequence;
    if (!fits || (isNewToHead && !isEventSignedBy(event, signer))) {
      return damaged("EVENT_ALTERED", sequence);
    }
    keys.set(event.idempotency_key, record.key);
    tail = {
      sequence,
      hash: eventHash(event),
      latestOccurredAtMs: Math.max(tail.latestOccurredAtMs, event.occurred_at_ms),
    };
    if (sequence === head.sequence) hashAtHead = tail.hash;
  }

  if (tail.sequence < Math.max(head.sequence, acknowledgedThrough)) {
    return damaged("LAST_EVENTS_MISSING", tail.sequence + 1);
  }
  if (hashAtHead !== head.hash && head.sequence > 0) return damaged("EVENT_ALTERED", head.sequence);

  const headMoved = tail.sequence > head.sequence;
  if (headMoved) {
    const latestOccurredAtMs = Math.max(tail.latestOccurredAtMs, head.latestOccurredAtMs);
    await writeState(tx, "head", { ...tail, latestOccurredAtMs });
  }
  const keysRepaired = await repairKeys(tx, keys);
  return { state: "SOUND", repaired: headMoved || keysRepaired };
}

async function repairKeys(
  tx: RecordTransaction,
  expected: ReadonlyMap<string, string>,
): Promise<boolean> {
  const wrong: string[] = [];
  const right = new Set<string>();
  for await (const { key, value } of everyRecord(tx, EVENT_KEYS)) {
    if (expected.get(key) === value) right.add(key);
    else wrong.push(key);
  }
  for (const key of wrong) await tx.delete(EVENT_KEYS, key);
  const missing = [...expected].filter(([key]) => !right.has(key));
  for (const [key, sequence] of missing) await tx.put(EVENT_KEYS, key, sequence);
  return wrong.length + missing.length > 0;
}
