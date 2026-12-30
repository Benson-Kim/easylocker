import type { Answers, LaterEventResult, Questions } from "@easylocker/contracts";

import type { SyncAnswer, SyncTransport } from "../ports";
import type { BatchAnswer, EventBatch } from "../wire/batch";
import { type DeviceEvent, eventHash } from "../wire/deviceEvent";

/** Keeps the first event under each number and acknowledges as the simulator's server does. */
export class FakeServer implements SyncTransport {
  readonly events = new Map<number, DeviceEvent>();
  readonly conflicting: DeviceEvent[] = [];
  readonly batches: EventBatch[] = [];
  status: BatchAnswer["device_status"] = "ACTIVE";
  /** The newer forms this server says it can read. */
  accepts: unknown = undefined;
  timeMs: number | null = null;
  /** What it says about a record. Without this it says nothing, as an earlier release. */
  judge: ((event: DeviceEvent) => LaterEventResult["outcome"]) | null = null;
  /** What it says when a phone asks what became of its records. */
  readonly became = new Map<number, LaterEventResult>();
  readonly asked: Questions["POST /device-outcomes"][] = [];

  async exchange(batch: EventBatch): Promise<SyncAnswer> {
    this.batches.push(batch);
    for (const event of batch.events) {
      const held = this.events.get(event.sequence);
      if (held === undefined) this.events.set(event.sequence, event);
      else if (eventHash(held) !== eventHash(event)) this.conflicting.push(event);
    }
    return this.answer(batch);
  }

  private conflictAt({ events }: EventBatch): number | null {
    const differs = (event: DeviceEvent) => {
      const held = this.events.get(event.sequence);
      return held !== undefined && eventHash(held) !== eventHash(event);
    };
    return events.find(differs)?.sequence ?? null;
  }

  get through(): number {
    let through = 0;
    while (this.events.has(through + 1)) through += 1;
    return through;
  }

  private resultsOf({ events }: EventBatch, judge: NonNullable<FakeServer["judge"]>) {
    return events.map((event) => ({
      sequence: event.sequence,
      outcome: judge(event),
      reason: null,
    }));
  }

  /** What the real one says about a record that settled itself, but for `change`. */
  settle(sequence: number, change: Partial<LaterEventResult> = {}): void {
    this.became.set(sequence, {
      sequence,
      outcome: "APPLIED",
      reason: null,
      awaits_other_side: false,
      corrected_at_ms: null,
      with_you: null,
      left_while_stopped: false,
      ...change,
    });
  }

  tells(
    asked: Questions["POST /device-outcomes"],
    throughMs: number,
  ): Answers["POST /device-outcomes"] {
    this.asked.push(asked);
    return {
      as_of: new Date(throughMs).toISOString(),
      log_of: asked.log_of,
      through_ms: throughMs,
      next_after: null,
      results: [...this.became.values()].filter(({ sequence }) => sequence > asked.after),
    };
  }

  answer(batch: EventBatch, through = this.through): SyncAnswer {
    const answer: Partial<Answers["POST /device-events"]> = {
      batch_id: batch.batch_id,
      device_id: batch.device_id,
      acknowledged_through: through,
      conflict_at: this.conflictAt(batch),
      device_status: this.status,
      ...(this.accepts === undefined
        ? {}
        : { accepts: this.accepts as BatchAnswer["accepts"] & [] }),
      ...(this.judge === null ? {} : { results: this.resultsOf(batch, this.judge) }),
    };
    return { body: answer, serverTimeMs: this.timeMs };
  }
}
