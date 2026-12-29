import { SEED_BYTES } from "../crypto";
import { OfflineError, TransportError } from "../errors";
import type {
  Clock,
  RandomSource,
  SecureKeyStore,
  SyncAnswer,
  SyncTransport,
  TextFile,
  Timer,
} from "../ports";
import type { EventBatch } from "../wire/batch";

export class FakeClock implements Clock {
  constructor(public now = 1_799_035_200_000) {}

  nowMs(): number {
    return this.now;
  }
}

/** Repeatable bytes. Never use it outside tests. */
export class CountingRandom implements RandomSource {
  private drawn = 0;

  constructor(private readonly start = 1) {}

  bytes(count: number): Uint8Array {
    return Uint8Array.from({ length: count }, () => {
      this.drawn += 1;
      return (this.start * 97 + this.drawn * 31 + (this.drawn >> 3)) % 256;
    });
  }
}

/** Every wait ends at once and is written down, except the ones listed in `hold`. */
export class InstantTimer implements Timer {
  readonly waits: number[] = [];

  constructor(private readonly hold: ReadonlySet<number> = new Set()) {}

  wait(durationMs: number, signal?: AbortSignal): Promise<void> {
    if (this.hold.has(durationMs)) {
      return new Promise((resolve) => signal?.addEventListener("abort", () => resolve()));
    }
    this.waits.push(durationMs);
    return Promise.resolve();
  }
}

export class MemoryKeyStore implements SecureKeyStore {
  readonly values = new Map<string, string>();
  /** Fails the write or removal with this number, counted from now. */
  failAt = 0;

  async read(name: string): Promise<string | null> {
    return this.values.get(name) ?? null;
  }

  async write(name: string, value: string): Promise<void> {
    this.step();
    this.values.set(name, value);
  }

  async remove(name: string): Promise<void> {
    this.step();
    this.values.delete(name);
  }

  private step(): void {
    if (this.failAt > 0 && --this.failAt === 0) {
      throw new OfflineError("STORAGE_FAILED", "the key store failed on purpose");
    }
  }
}

export class MemoryTextFile implements TextFile {
  text: string | null = null;
  isBroken = false;
  /** Fails the write or removal with this number, counted from now. */
  failAt = 0;

  async read(): Promise<string | null> {
    this.step();
    return this.text;
  }

  async write(text: string): Promise<void> {
    this.change();
    this.text = text;
  }

  async remove(): Promise<void> {
    this.change();
    this.text = null;
  }

  private change(): void {
    this.step();
    if (this.failAt > 0 && --this.failAt === 0) {
      throw new OfflineError("STORAGE_FAILED", "the file failed on purpose");
    }
  }

  private step(): void {
    if (this.isBroken) throw new OfflineError("STORAGE_FAILED", "the file failed on purpose");
  }
}

export function seedOf(byte: number): Uint8Array {
  return new Uint8Array(SEED_BYTES).fill(byte);
}

type Reply = (batch: EventBatch) => SyncAnswer | Promise<SyncAnswer>;

/** Answers from a list of replies, then with the last one again. Keeps every batch it saw. */
export class ScriptedTransport implements SyncTransport {
  readonly batches: EventBatch[] = [];
  private readonly replies: Reply[];

  constructor(...replies: Reply[]) {
    this.replies = replies;
  }

  async exchange(batch: EventBatch): Promise<SyncAnswer> {
    this.batches.push(batch);
    const reply = this.replies.length > 1 ? this.replies.shift() : this.replies[0];
    if (reply === undefined) throw new TransportError("NO_ANSWER");
    return reply(batch);
  }
}
