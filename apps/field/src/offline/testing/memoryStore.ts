import { OfflineError } from "../errors";
import type { DurableStore, RecordTransaction, StoredRecord } from "../ports";

type Records = Map<string, string>;

export type Fault =
  /** One step fails and the app goes on. */
  | "ERROR"
  /** The process dies at that step. Only `restart` brings the store back. */
  | "POWER";

const SEPARATOR = "\u0000";

function address(collection: string, key: string): string {
  return `${collection}${SEPARATOR}${key}`;
}

/**
 * What survives a power cut, shared by every store opened on it. Each call to a store is one step,
 * and a commit is two: just before the changes are kept, and just after.
 */
export class MemoryDisk {
  records: Records = new Map();
  capacity = Number.POSITIVE_INFINITY;
  steps = 0;
  private fault: { readonly atStep: number; readonly kind: Fault } | null = null;
  private isPowered = true;
  private lock: Promise<unknown> = Promise.resolve();

  /** Fail the step with this number, counted from now. */
  failAt(step: number, kind: Fault): void {
    this.fault = { atStep: this.steps + step, kind };
  }

  restart(): void {
    this.fault = null;
    this.isPowered = true;
  }

  step(): void {
    this.steps += 1;
    if (this.fault?.atStep === this.steps) {
      this.isPowered = this.fault.kind === "ERROR";
      this.fault = null;
      throw new OfflineError("STORAGE_FAILED", "the storage failed on purpose");
    }
    if (!this.isPowered) throw new OfflineError("STORAGE_FAILED", "the power is off");
  }

  inTurn<Result>(work: () => Promise<Result>): Promise<Result> {
    const turn = this.lock.then(work);
    this.lock = turn.catch(() => undefined);
    return turn;
  }

  /** Resolves once every transaction asked for so far has ended. */
  async idle(): Promise<void> {
    await this.lock;
  }

  /** Change a stored value behind the app's back. */
  tamper(collection: string, key: string, change: (value: string) => string | null): void {
    const at = address(collection, key);
    const value = change(this.records.get(at) ?? "");
    if (value === null) this.records.delete(at);
    else this.records.set(at, value);
  }

  copy(): MemoryDisk {
    const disk = new MemoryDisk();
    disk.records = new Map(this.records);
    return disk;
  }
}

export class MemoryStore implements DurableStore {
  constructor(private readonly disk: MemoryDisk) {}

  transaction<Result>(work: (tx: RecordTransaction) => Promise<Result>): Promise<Result> {
    const { disk } = this;
    return disk.inTurn(async () => {
      disk.step();
      const tx = new MemoryTransaction(disk);
      try {
        const result = await work(tx);
        disk.step();
        disk.records = tx.changed;
        disk.step();
        return result;
      } finally {
        tx.close();
      }
    });
  }
}

class MemoryTransaction implements RecordTransaction {
  readonly changed: Records;
  private isOpen = true;

  constructor(private readonly disk: MemoryDisk) {
    this.changed = new Map(disk.records);
  }

  close(): void {
    this.isOpen = false;
  }

  async get(collection: string, key: string): Promise<string | null> {
    this.step();
    return this.changed.get(address(collection, key)) ?? null;
  }

  async list(
    collection: string,
    { after = "", limit }: { readonly after?: string; readonly limit: number },
  ): Promise<readonly StoredRecord[]> {
    this.step();
    const prefix = address(collection, "");
    return [...this.changed]
      .filter(([at]) => at.startsWith(prefix))
      .map(([at, value]) => ({ key: at.slice(prefix.length), value }))
      .filter(({ key }) => key > after)
      .sort((a, b) => (a.key < b.key ? -1 : 1))
      .slice(0, limit);
  }

  async insert(collection: string, key: string, value: string): Promise<void> {
    this.step();
    if (this.changed.has(address(collection, key))) {
      throw new OfflineError("RECORD_EXISTS", "this record is already stored");
    }
    this.write(address(collection, key), value);
  }

  async put(collection: string, key: string, value: string): Promise<void> {
    this.step();
    this.write(address(collection, key), value);
  }

  async delete(collection: string, key: string): Promise<void> {
    this.step();
    this.changed.delete(address(collection, key));
  }

  async clear(): Promise<void> {
    this.step();
    this.changed.clear();
  }

  private write(at: string, value: string): void {
    this.changed.set(at, value);
    let size = 0;
    for (const [key, stored] of this.changed) size += key.length + stored.length;
    if (size > this.disk.capacity) {
      throw new OfflineError("STORAGE_FULL", "there is no room left on this device");
    }
  }

  private step(): void {
    if (!this.isOpen) throw new OfflineError("STORAGE_FAILED", "the transaction has ended");
    this.disk.step();
  }
}
