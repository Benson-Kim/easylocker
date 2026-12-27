import { type CodeCheck, CodeDesk, type CodeResult } from "./codeDesk";
import { newId } from "./crypto";
import { EventLog } from "./eventLog";
import { GrantVault } from "./grantVault";
import { LeftBehind } from "./leftBehind";
import type { Pairing } from "./pairing";
import type { Clock, DurableStore, RandomSource, SyncTransport, Timer } from "./ports";
import { readState } from "./records";
import { type FieldRecord, type RecordableKind, Recorder } from "./recorder";
import { DEFAULT_SETTINGS, type FieldSettings } from "./settings";
import { StatusFeed } from "./statusFeed";
import { SyncQueue, type SyncReport } from "./syncQueue";
import type { DeviceEvent } from "./wire/deviceEvent";

export interface FieldCoreOptions {
  readonly pairing: Pairing;
  readonly store: DurableStore;
  readonly transport: SyncTransport;
  readonly clock: Clock;
  readonly timer: Timer;
  readonly random: RandomSource;
  readonly settings?: FieldSettings;
}

/** What screens and background tasks use on a paired phone. `startField` opens it. */
export class FieldCore {
  private constructor(
    private readonly random: RandomSource,
    private readonly recorder: Recorder,
    private readonly desk: CodeDesk,
    private readonly queue: SyncQueue,
    readonly log: EventLog,
    readonly grants: GrantVault,
    readonly status: StatusFeed,
    readonly left: LeftBehind,
    private readonly store: DurableStore,
  ) {}

  static async open(options: FieldCoreOptions): Promise<FieldCore> {
    const { store, clock, transport, timer, random, settings = DEFAULT_SETTINGS } = options;
    const { deviceId, signer, verifierKey, platform } = options.pairing;
    const log = await EventLog.open({ deviceId, signer, store, clock });
    const grants = new GrantVault({ deviceId, platform, store });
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
      new LeftBehind(store),
      store,
    );
  }

  newIdempotencyKey(): string {
    return newId(this.random);
  }

  /**
   * Whether the server said in its last answer that it can read this newer form. An earlier server
   * would set it aside for good, so without a word from it the older form is written.
   */
  async serverReads(form: string): Promise<boolean> {
    const said = await this.store.transaction((tx) =>
      readState<{ readonly forms: readonly string[] }>(tx, "server_reads"),
    );
    return said?.forms.includes(form) ?? false;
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

  /** `isUrgent` does not wait for the next try. The order of the records stays as it is. */
  async sync(isUrgent = false): Promise<SyncReport> {
    this.status.syncStarted();
    let report: SyncReport | null = null;
    try {
      report = await (isUrgent ? this.queue.hurry() : this.queue.sync());
      return report;
    } finally {
      this.status.syncEnded(report);
      void this.status.refresh();
    }
  }
}
