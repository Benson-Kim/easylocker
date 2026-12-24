import { type CodeCheck, CodeDesk, type CodeResult } from "./codeDesk";
import { newId } from "./crypto";
import { OfflineError } from "./errors";
import { EventLog } from "./eventLog";
import { GrantVault } from "./grantVault";
import { loadPairing } from "./pairing";
import type {
  Clock,
  DurableStore,
  RandomSource,
  SecureKeyStore,
  SyncTransport,
  Timer,
} from "./ports";
import { type FieldRecord, type RecordableKind, Recorder } from "./recorder";
import { DEFAULT_SETTINGS, type FieldSettings } from "./settings";
import { StatusFeed } from "./statusFeed";
import { SyncQueue, type SyncReport } from "./syncQueue";
import type { DeviceEvent } from "./wire/deviceEvent";

export interface FieldCoreOptions {
  readonly keys: SecureKeyStore;
  readonly store: DurableStore;
  readonly transport: SyncTransport;
  readonly clock: Clock;
  readonly timer: Timer;
  readonly random: RandomSource;
  readonly settings?: FieldSettings;
}

/** What screens and background tasks use. */
export class FieldCore {
  private constructor(
    private readonly random: RandomSource,
    private readonly recorder: Recorder,
    private readonly desk: CodeDesk,
    private readonly queue: SyncQueue,
    readonly log: EventLog,
    readonly grants: GrantVault,
    readonly status: StatusFeed,
  ) {}

  static async open(options: FieldCoreOptions): Promise<FieldCore> {
    const { store, clock, transport, timer, random, settings = DEFAULT_SETTINGS } = options;
    const pairing = await loadPairing(options.keys);
    if (pairing === null) throw new OfflineError("NOT_PAIRED", "this device is not paired");
    const { deviceId, signer, verifierKey, platformPublicKey } = pairing;
    const log = await EventLog.open({ deviceId, signer, store, clock });
    const grants = new GrantVault({ deviceId, platformPublicKey, store });
    const status = new StatusFeed({ store, clock, health: log.health, caps: settings.caps });
    await status.refresh();
    return new FieldCore(
      random,
      new Recorder(log),
      new CodeDesk({ verifierKey, store, clock, log }),
      new SyncQueue({
        deviceId,
        store,
        log,
        grants,
        transport,
        clock,
        timer,
        random,
        settings: settings.sync,
      }),
      log,
      grants,
      status,
    );
  }

  newIdempotencyKey(): string {
    return newId(this.random);
  }

  async record<Kind extends RecordableKind>(entry: FieldRecord<Kind>): Promise<DeviceEvent> {
    const event = await this.recorder.record(entry);
    void this.status.refresh();
    return event;
  }

  async checkCode(request: CodeCheck): Promise<CodeResult> {
    const result = await this.desk.check(request);
    void this.status.refresh();
    return result;
  }

  async sync(): Promise<SyncReport> {
    this.status.syncStarted();
    let report: SyncReport | null = null;
    try {
      report = await this.queue.sync();
      return report;
    } finally {
      this.status.syncEnded(report);
      void this.status.refresh();
    }
  }
}
