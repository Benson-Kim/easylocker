import type { DeviceStatus } from "@easylocker/rules";

import { type LogHealth, readQueue } from "./eventLog";
import { countLeft } from "./leftBehind";
import type { Clock, DurableStore } from "./ports";
import { readStanding, type StopReason } from "./standing";
import { readLastSync, type SyncReport } from "./syncQueue";

export interface QueueCaps {
  readonly maxPending: number;
  readonly maxPendingAgeMs: number;
}

export interface FieldStatus {
  readonly pendingCount: number;
  /** What a lost key signed before this phone was paired again, and the server has not got. */
  readonly leftCount: number;
  readonly oldestUnsyncedAgeMs: number | null;
  /** Past a cap the phone still records. Someone has to get it online. */
  readonly queueAlert: "TOO_MANY" | "TOO_OLD" | null;
  readonly syncing: boolean;
  readonly lastSync: SyncReport | null;
  readonly deviceStatus: DeviceStatus;
  readonly stopped: StopReason | null;
  /** Device clock minus server time, when it is off by more than the allowance. */
  readonly clockOffsetMs: number | null;
  readonly serverMissesDeletedEvents: boolean;
  readonly log: LogHealth;
  /** False when the store could not be read, so the other values may be old. */
  readonly isCurrent: boolean;
}

export interface StatusFeedOptions {
  readonly store: DurableStore;
  readonly clock: Clock;
  readonly health: LogHealth;
  readonly caps: QueueCaps;
}

/** The latest status and who wants to know. `getSnapshot` changes only when a value changes. */
export class StatusFeed {
  private readonly listeners = new Set<() => void>();
  private snapshot: FieldStatus;

  constructor(private readonly options: StatusFeedOptions) {
    this.snapshot = {
      pendingCount: 0,
      leftCount: 0,
      oldestUnsyncedAgeMs: null,
      queueAlert: null,
      syncing: false,
      lastSync: null,
      deviceStatus: "REGISTERED",
      stopped: null,
      clockOffsetMs: null,
      serverMissesDeletedEvents: false,
      log: options.health,
      isCurrent: false,
    };
  }

  readonly getSnapshot = (): FieldStatus => this.snapshot;

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  syncStarted(): void {
    this.update({ syncing: true });
  }

  syncEnded(lastSync: SyncReport | null): void {
    this.update({ syncing: false, ...(lastSync === null ? {} : { lastSync }) });
  }

  /** Read the store again. Call it on a timer too, because the age grows. */
  async refresh(): Promise<void> {
    this.update(await this.read().catch(() => ({ isCurrent: false })));
  }

  private async read(): Promise<Partial<FieldStatus>> {
    const { store, clock, caps } = this.options;
    const [queue, standing, lastSync, leftCount] = await store.transaction(
      async (tx) =>
        [
          await readQueue(tx),
          await readStanding(tx),
          await readLastSync(tx),
          await countLeft(tx),
        ] as const,
    );
    const nowMs = Math.max(clock.nowMs(), queue.latestEventAtMs);
    const { pendingCount, oldestPendingAtMs } = queue;
    const ageMs = oldestPendingAtMs === null ? null : nowMs - oldestPendingAtMs;
    const isTooOld = ageMs !== null && ageMs > caps.maxPendingAgeMs;
    const known = this.snapshot.lastSync;
    return {
      pendingCount,
      leftCount,
      oldestUnsyncedAgeMs: ageMs,
      queueAlert: isTooOld ? "TOO_OLD" : pendingCount > caps.maxPending ? "TOO_MANY" : null,
      lastSync: known ?? lastSync,
      deviceStatus: standing.status,
      stopped: standing.stopped,
      clockOffsetMs: standing.clockOffsetMs,
      serverMissesDeletedEvents: queue.serverMissesDeletedEvents,
      isCurrent: true,
    };
  }

  private update(change: Partial<FieldStatus>): void {
    const next = { ...this.snapshot, ...change };
    if (JSON.stringify(next) === JSON.stringify(this.snapshot)) return;
    this.snapshot = next;
    for (const listener of [...this.listeners]) listener();
  }
}
