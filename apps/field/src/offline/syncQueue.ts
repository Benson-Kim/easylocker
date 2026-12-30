import { type RetryPolicy, retryDelayMs } from "./backoff";
import { newId } from "./crypto";
import { OfflineError, TransportError, type TransportFailure } from "./errors";
import { type EventLog, readQueue, type Retention } from "./eventLog";
import { correctLatestTimeSeen, disarmAll, type GrantVault } from "./grantVault";
import type {
  Clock,
  DurableStore,
  RandomSource,
  RecordTransaction,
  SyncAnswer,
  SyncTransport,
  Timer,
} from "./ports";
import { forgetSpots, readSpot, type SaltedPosition } from "./positions";
import { readState, writeState } from "./records";
import {
  mayStillSend,
  readStanding,
  type Standing,
  type StopReason,
  writeStanding,
} from "./standing";
import { type BatchAnswer, type EventBatch, formsIn, parseAnswer } from "./wire/batch";

export type SyncOutcome =
  | "IN_SYNC"
  | TransportFailure
  /** The server answered but still lacks what was sent. */
  | "NO_PROGRESS"
  /** The storage is a copy or was restored, so nothing more is sent. */
  | "STOPPED"
  | "LOG_DAMAGED"
  | "STORAGE_FAILED";

export interface SyncReport {
  readonly outcome: SyncOutcome;
  readonly atMs: number;
}

export interface SyncSettings {
  readonly batchSize: number;
  readonly answerTimeoutMs: number;
  readonly retry: RetryPolicy;
  readonly retention: Retention;
  readonly grantMemoryMs: number;
  readonly clockSkewMs: number;
}

export interface SyncQueueOptions {
  readonly deviceId: string;
  readonly store: DurableStore;
  readonly log: EventLog;
  readonly grants: Pick<GrantVault, "forget">;
  readonly transport: SyncTransport;
  readonly clock: Clock;
  readonly timer: Timer;
  readonly random: RandomSource;
  readonly settings: SyncSettings;
}

type Attempt =
  | { readonly result: "PROGRESS" }
  | { readonly result: "RETRY"; readonly outcome: SyncOutcome; readonly retryAfterMs: number }
  | { readonly result: "END"; readonly outcome: SyncOutcome };

const PROGRESS: Attempt = { result: "PROGRESS" };
const end = (outcome: SyncOutcome): Attempt => ({ result: "END", outcome });
const retry = (outcome: SyncOutcome, retryAfterMs = 0): Attempt => ({
  result: "RETRY",
  outcome,
  retryAfterMs,
});

export function readLastSync(tx: RecordTransaction): Promise<SyncReport | null> {
  return readState<SyncReport>(tx, "last_sync");
}

/** Sends what the server has not acknowledged. The only place that retries. */
export class SyncQueue {
  private running: Promise<SyncReport> | null = null;
  private askedAgain = false;
  private serverTimeMs: number | null = null;
  private pause: AbortController | null = null;

  constructor(private readonly options: SyncQueueOptions) {}

  /** A call during a run joins it, and the run looks once more before it ends. */
  sync(): Promise<SyncReport> {
    this.askedAgain = true;
    this.running ??= this.run();
    return this.running;
  }

  /** For what cannot wait: ends the pause between two tries, and starts to count them again. */
  hurry(): Promise<SyncReport> {
    this.pause?.abort();
    return this.sync();
  }

  private async run(): Promise<SyncReport> {
    try {
      let outcome: SyncOutcome;
      do {
        this.askedAgain = false;
        outcome = await this.drain();
        if (outcome === "IN_SYNC") await this.tidy();
      } while (this.askedAgain && outcome === "IN_SYNC");
      return await this.report(outcome);
    } catch (error) {
      if (!(error instanceof OfflineError)) throw error;
      return { outcome: "STORAGE_FAILED", atMs: this.options.clock.nowMs() };
    } finally {
      this.running = null;
    }
  }

  private async drain(): Promise<SyncOutcome> {
    const { timer, random, settings } = this.options;
    let failuresInARow = 0;
    let retries = 0;
    for (;;) {
      const attempt = await this.attempt();
      if (attempt.result === "END") return attempt.outcome;
      if (attempt.result === "PROGRESS") {
        failuresInARow = 0;
        continue;
      }
      if (retries >= settings.retry.maxRetries) return attempt.outcome;
      retries += 1;
      failuresInARow += 1;
      const delayMs = retryDelayMs(settings.retry, failuresInARow, random);
      this.pause = new AbortController();
      await timer.wait(Math.max(delayMs, attempt.retryAfterMs), this.pause.signal);
      if (this.pause.signal.aborted) retries = 0;
      this.pause = null;
    }
  }

  private async attempt(): Promise<Attempt> {
    const batch = await this.nextBatch();
    if (typeof batch === "string") return end(batch);
    let answer: SyncAnswer;
    try {
      answer = await this.exchange(batch);
    } catch (error) {
      const { failure, retryAfterMs } =
        error instanceof TransportError ? error : new TransportError("NO_ANSWER");
      return failure === "REFUSED" ? end(failure) : retry(failure, retryAfterMs);
    }
    const parsed = parseAnswer(answer.body, batch);
    if (parsed === null) return retry("NO_ANSWER");
    this.serverTimeMs = answer.serverTimeMs;
    return this.settle(batch, parsed, answer.serverTimeMs);
  }

  private async nextBatch(): Promise<EventBatch | SyncOutcome> {
    const { store, log, deviceId, clock, random, settings } = this.options;
    const { standing, queue, events, positions } = await store.transaction(async (tx) => {
      const events = await log.unacknowledgedWithin(tx, settings.batchSize);
      const positions: SaltedPosition[] = [];
      for (const { sequence } of events) {
        const spot = await readSpot(tx, sequence);
        if (spot !== null) positions.push(spot);
      }
      const [standing, queue] = [await readStanding(tx), await readQueue(tx)];
      return { standing, queue, events, positions };
    });
    if (!mayStillSend(standing)) return "STOPPED";
    if (events.length === 0) {
      const isClean = log.health.state === "SOUND" && queue.pendingCount === 0;
      return isClean ? "IN_SYNC" : "LOG_DAMAGED";
    }
    return {
      batch_id: newId(random),
      device_id: deviceId,
      sent_at_ms: clock.nowMs(),
      events,
      ...(positions.length === 0 ? {} : { positions }),
    };
  }

  private async exchange(batch: EventBatch): Promise<SyncAnswer> {
    const { transport, timer, settings } = this.options;
    const request = new AbortController();
    const patience = new AbortController();
    const givenUp = timer.wait(settings.answerTimeoutMs, patience.signal).then(() => {
      request.abort();
      throw new TransportError("NO_ANSWER");
    });
    try {
      return await Promise.race([transport.exchange(batch, request.signal), givenUp]);
    } finally {
      givenUp.catch(() => undefined);
      patience.abort();
    }
  }

  /**
   * The mark never passes the batch that was answered. A higher number can cover events this
   * device wrote since, and the server may hold different ones under those numbers.
   */
  private settle(
    batch: EventBatch,
    answer: BatchAnswer,
    serverTimeMs: number | null,
  ): Promise<Attempt> {
    const { store, clock, settings } = this.options;
    const first = batch.events[0]?.sequence ?? 0;
    const last = batch.events.at(-1)?.sequence ?? 0;
    const through = Math.min(answer.acknowledged_through, last);
    return store.transaction(async (tx) => {
      const standing = await readStanding(tx);
      if (!mayStillSend(standing)) return end("STOPPED");
      const { lastSequence } = await readQueue(tx);
      const stopped = stopReason(answer, lastSequence) ?? standing.stopped;
      const offsetMs = serverTimeMs === null ? null : clock.nowMs() - serverTimeMs;
      const isOff = offsetMs !== null && Math.abs(offsetMs) > settings.clockSkewMs;
      const next: Standing = {
        acknowledgedThrough: standing.acknowledgedThrough,
        status: standing.status === "REVOKED" ? "REVOKED" : answer.device_status,
        stopped,
        clockOffsetMs: serverTimeMs === null ? standing.clockOffsetMs : isOff ? offsetMs : null,
      };
      const isTrusted = mayStillSend(next);
      await writeState(tx, "server_reads", { forms: formsIn(answer) });
      await writeStanding(tx, isTrusted ? { ...next, acknowledgedThrough: through } : next);
      if (isTrusted) await forgetSpots(tx, first, through);
      if (stopped !== null && standing.stopped === null) await disarmAll(tx);
      if (serverTimeMs !== null) {
        await correctLatestTimeSeen(tx, serverTimeMs, settings.clockSkewMs);
      }
      if (!isTrusted) return end("STOPPED");
      return through >= first ? PROGRESS : retry("NO_PROGRESS");
    });
  }

  private async tidy(): Promise<void> {
    const { log, grants, settings } = this.options;
    await log.forget(settings.retention, this.serverTimeMs);
    if (this.serverTimeMs !== null) {
      await grants.forget(this.serverTimeMs - settings.grantMemoryMs);
    }
  }

  private async report(outcome: SyncOutcome): Promise<SyncReport> {
    const { store, clock } = this.options;
    const report: SyncReport = { outcome, atMs: clock.nowMs() };
    await store.transaction((tx) => writeState(tx, "last_sync", report));
    return report;
  }
}

function stopReason(answer: BatchAnswer, lastSequence: number): StopReason | null {
  if (answer.conflict_at !== null) return "SERVER_HOLDS_ANOTHER_EVENT";
  if (answer.acknowledged_through > lastSequence) return "SERVER_KNOWS_MORE";
  return answer.device_status === "REVOKED" ? "REVOKED" : null;
}
