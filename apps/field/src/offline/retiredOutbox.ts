import { verifierOf } from "./crypto";
import { OfflineError } from "./errors";
import { EventLog, readLogOwner, readQueue } from "./eventLog";
import type {
  Clock,
  DurableStore,
  PublicKey,
  RandomSource,
  Signer,
  SyncTransport,
  Timer,
} from "./ports";
import type { FieldSettings } from "./settings";
import { SyncQueue, type SyncReport } from "./syncQueue";

export interface RetiredOutboxOptions {
  readonly store: DurableStore;
  readonly transport: SyncTransport;
  readonly clock: Clock;
  readonly timer: Timer;
  readonly random: RandomSource;
  readonly settings: FieldSettings;
}

/** Checks what the lost key signed. It can sign nothing more. */
function signerWithoutKey(key: PublicKey): Signer {
  return {
    ...verifierOf(key),
    sign: () => Promise.reject(new OfflineError("NOT_PAIRED", "the signing key is gone")),
  };
}

/** The log of a device whose key is lost. Its events are signed already, so they can still go. */
export class RetiredOutbox {
  private constructor(
    private readonly store: DurableStore,
    private readonly queue: SyncQueue,
  ) {}

  /** Null when the store holds no log. */
  static async open(options: RetiredOutboxOptions): Promise<RetiredOutbox | null> {
    const { store, clock, settings } = options;
    const owner = await store.transaction(readLogOwner);
    if (owner === null) return null;
    const { deviceId } = owner;
    const log = await EventLog.open({
      deviceId,
      signer: signerWithoutKey(owner.key),
      store,
      clock,
    });
    const grants = { forget: () => Promise.resolve() };
    const queue = new SyncQueue({ ...options, deviceId, log, grants, settings: settings.sync });
    return new RetiredOutbox(store, queue);
  }

  async unsentEvents(): Promise<number> {
    return (await this.store.transaction(readQueue)).pendingCount;
  }

  send(): Promise<SyncReport> {
    return this.queue.sync();
  }
}
