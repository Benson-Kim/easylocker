import type { SyncAnswer, SyncTransport } from "../ports";
import type { EventBatch } from "../wire/batch";
import { type DeviceEvent, eventHash } from "../wire/deviceEvent";

/** Keeps the first event under each number and acknowledges as the simulator's server does. */
export class FakeServer implements SyncTransport {
  readonly events = new Map<number, DeviceEvent>();
  readonly conflicting: DeviceEvent[] = [];
  readonly batches: EventBatch[] = [];
  status = "ACTIVE";
  /** The newer forms this server says it can read. */
  accepts: unknown = undefined;
  timeMs: number | null = null;
  /** What it says about a record. Without this it says nothing, as an earlier release. */
  judge: ((event: DeviceEvent) => string) | null = null;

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

  private resultsOf({ events }: EventBatch, judge: (event: DeviceEvent) => string) {
    return events.map((event) => ({
      sequence: event.sequence,
      outcome: judge(event),
      reason: null,
    }));
  }

  answer(batch: EventBatch, through = this.through): SyncAnswer {
    return {
      body: {
        batch_id: batch.batch_id,
        device_id: batch.device_id,
        acknowledged_through: through,
        conflict_at: this.conflictAt(batch),
        device_status: this.status,
        ...(this.accepts === undefined ? {} : { accepts: this.accepts }),
        ...(this.judge === null ? {} : { results: this.resultsOf(batch, this.judge) }),
      },
      serverTimeMs: this.timeMs,
    };
  }
}
