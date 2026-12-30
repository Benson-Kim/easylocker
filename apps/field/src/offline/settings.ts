import type { QueueCaps } from "./statusFeed";
import type { SyncSettings } from "./syncQueue";

const SECOND = 1_000;
const MINUTE = 60 * SECOND;
const DAY = 24 * 60 * MINUTE;

export interface FieldSettings {
  readonly sync: SyncSettings;
  readonly caps: QueueCaps;
}

/** Starting values. The skew must equal the server's `custody.clock_skew_minutes`. */
export const DEFAULT_SETTINGS: FieldSettings = {
  sync: {
    batchSize: 50,
    answerTimeoutMs: 30 * SECOND,
    retry: { baseMs: 2 * SECOND, capMs: 2 * MINUTE, maxRetries: 6 },
    retention: { minKept: 100, maxKept: 2_000, maxAgeMs: 14 * DAY },
    grantMemoryMs: 14 * DAY,
    clockSkewMs: 10 * MINUTE,
  },
  caps: { maxPending: 300, maxPendingAgeMs: DAY },
};
