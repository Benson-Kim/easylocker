import type { CodeEntry } from "@easylocker/rules";

import { OfflineError } from "../offline/errors";
import type { CodeResult } from "../offline/codeDesk";
import type { FieldCore } from "../offline/fieldCore";
import type { Clock } from "../offline/ports";
import type { FieldRecord, RecordableKind } from "../offline/recorder";
import type { DeviceEvent } from "../offline/wire/deviceEvent";
import type { GrantRecord } from "../offline/wire/grantBatch";
import type { Circumstances } from "../offline/wire/payloads";
import type { Phone } from "../phone/ports";
import type { Held } from "../screens/home";
import type { WorkTime } from "../screens/me";
import type { ShownRecord } from "../screens/records";
import type { CodesAnswer, KnownParcel } from "../server/fetchCodes";
import type { HandInAnswer } from "../server/handInLeft";
import type { Rider } from "../server/session";
import { type Answer, answered } from "../work/answer";
import type { AppRecords } from "../work/appRecords";
import { type Book, type Custody, ParcelBook, recordLines } from "../work/parcelBook";
import type { Job, JobParcel, ServerWork, Shift, Work } from "../work/ports";
import { type EarlyReason, type Visit, Visits } from "../work/visits";

export type Grant = Omit<GrantRecord, "verifier">;

export interface DeskView {
  readonly isRead: boolean;
  /** False when the phone could not read its own store, so what is shown may be old. */
  readonly isCurrent: boolean;
  readonly held: readonly Held[];
  readonly unconfirmed: readonly Held[];
  readonly refused: readonly Held[];
  readonly toGive: readonly Held[];
  readonly stillHere: readonly Held[];
  readonly given: readonly Held[];
  readonly visits: readonly Visit[];
  readonly grants: readonly Grant[];
  readonly parcels: readonly KnownParcel[];
  readonly work: Answer<Work> | null;
  readonly shift: Answer<Shift> | null;
  readonly time: WorkTime;
  readonly codes: CodesAnswer | null;
  readonly handIn: HandInAnswer | null;
  readonly notSent: number;
}

const NOTHING_YET: DeskView = {
  isRead: false,
  isCurrent: true,
  held: [],
  unconfirmed: [],
  refused: [],
  toGive: [],
  stillHere: [],
  given: [],
  visits: [],
  grants: [],
  parcels: [],
  work: null,
  shift: null,
  time: { startedAtMs: null, breakSinceMs: null },
  codes: null,
  handIn: null,
  notSent: 0,
};

export interface RiderDeskOptions {
  readonly core: FieldCore;
  readonly deviceId: string;
  readonly rider: Rider;
  readonly records: AppRecords;
  readonly server: ServerWork;
  readonly phone: Pick<Phone, "battery" | "isOnline" | "onNetwork" | "onFront">;
  readonly clock: Clock;
  readonly fetchCodes: () => Promise<CodesAnswer>;
  readonly handInLeft: () => Promise<HandInAnswer>;
}

const TIME = "work_time";
const WORK = "work";
const OWN_JOBS = "own_jobs";

type KnownWork = Extract<Answer<Work>, { readonly state: "OK" }>;

/** Joins the phone's own records with what the server last said, and tells the screens. */
export class RiderDesk {
  readonly core: FieldCore;
  readonly deviceId: string;
  readonly rider: Rider;
  readonly server: ServerWork;
  readonly visits: Visits;
  private readonly book: ParcelBook;
  private readonly listeners = new Set<() => void>();
  private view: DeskView = NOTHING_YET;
  private waking: Promise<void> | null = null;
  /** Jobs that left the list while the parcel is still in this person's hand. */
  private ownJobs: readonly Job[] = [];
  private leftEarly: ReadonlyMap<string, EarlyReason | undefined> = new Map();

  constructor(private readonly options: RiderDeskOptions) {
    const { core, records, rider } = options;
    this.core = core;
    this.deviceId = options.deviceId;
    this.rider = rider;
    this.server = options.server;
    this.visits = new Visits(records);
    this.book = new ParcelBook(records, core.log, { kind: "RIDER", id: rider.id });
  }

  readonly getView = (): DeskView => this.view;

  readonly subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  };

  newKey(): string {
    return this.core.newIdempotencyKey();
  }

  /**
   * Reads and sends when the app opens, comes to the front or gets network, and now and then. The
   * core retries inside one run; this never does.
   */
  start(): () => void {
    void this.wake();
    const { phone } = this.options;
    const stops = [
      phone.onNetwork((isOnline) => {
        if (isOnline) void this.wake();
      }),
      phone.onFront(() => void this.wake()),
    ];
    return () => stops.forEach((stop) => stop());
  }

  /** Send, then fetch what the server has for this phone. A call during a run joins it. */
  wake(): Promise<void> {
    this.waking ??= this.sendAndFetch().finally(() => {
      this.waking = null;
    });
    return this.waking;
  }

  private async sendAndFetch(): Promise<void> {
    await this.refresh();
    if (this.options.phone.isOnline()) {
      await this.core.sync().catch(() => undefined);
      const codes = await this.options.fetchCodes().catch(() => "REFUSED" as const);
      this.update({ codes });
      const handIn = await this.options.handInLeft().catch(() => "NO_NETWORK" as const);
      if (handIn !== this.view.handIn) this.update({ handIn });
      await this.core.status.refresh();
    }
    await Promise.all([this.loadWork(), this.loadShift()]);
    await this.refresh();
  }

  /** Once a day this phone says that it is alive, so it hears when it was paused. */
  async heartbeat(idempotencyKey: string): Promise<void> {
    const battery = await this.options.phone.battery();
    const { pendingCount: unsynced } = this.core.status.getSnapshot();
    await this.record({
      kind: "HEARTBEAT",
      idempotencyKey,
      payload: {
        battery_pct: battery?.percent ?? 0,
        mains: battery?.isCharging ?? false,
        unsynced,
        booted: false,
        open_compartment_ids: [],
      },
    });
  }

  /** Resolves once the record is on the phone. Sending it starts after that and is not awaited. */
  async record<Kind extends RecordableKind>(entry: FieldRecord<Kind>): Promise<DeviceEvent> {
    const event = await this.core.record(entry);
    await this.refresh();
    void this.wake();
    return event;
  }

  async check(
    grantId: string,
    entry: CodeEntry,
    idempotencyKey: string,
    circumstances: Circumstances,
  ): Promise<{ readonly result: CodeResult; readonly triesLeft: number | null }> {
    try {
      const result = await this.core.checkCode({ grantId, entry, idempotencyKey, circumstances });
      return { result, triesLeft: await this.core.grants.triesLeft(grantId) };
    } finally {
      await this.refresh();
      void this.wake();
    }
  }

  async gave(parcelId: string): Promise<void> {
    await this.book.gave(parcelId, this.options.clock.nowMs());
    await this.refresh();
  }

  async stillHave(parcelId: string): Promise<void> {
    await this.book.stillHave(parcelId, this.options.clock.nowMs());
    await this.refresh();
  }

  async keepTime(time: WorkTime): Promise<void> {
    await this.options.records.write("app_state", TIME, time);
    await this.refresh();
  }

  async lines(limit: number) {
    const { lines, hasOlder } = await recordLines(this.core.log, this.options.records, limit);
    return { lines: lines.map((line) => this.shown(line)), hasOlder };
  }

  grantFor(parcelId: string, purpose: Grant["purpose"]): Grant | null {
    return (
      this.view.grants.find((grant) => grant.parcel_id === parcelId && grant.purpose === purpose) ??
      null
    );
  }

  jobOf(parcelId: string): Job | null {
    const { work } = this.view;
    if (work?.state !== "OK") return null;
    return (
      work.value.jobs.find(({ parcels }) => parcels.some((one) => one.parcelId === parcelId)) ??
      null
    );
  }

  parcelIdOf(trackingNumber: string): string | null {
    const fromJobs = this.jobParcels().find((one) => one.trackingNumber === trackingNumber);
    const known = this.view.parcels.find((one) => one.trackingNumber === trackingNumber);
    return fromJobs?.parcelId ?? known?.parcelId ?? null;
  }

  numberOf(parcelId: string): string | null {
    const known = this.view.parcels.find((one) => one.parcelId === parcelId);
    const fromJobs = this.jobParcels().find((one) => one.parcelId === parcelId);
    return known?.trackingNumber ?? fromJobs?.trackingNumber ?? null;
  }

  readonly refresh = async (): Promise<void> => {
    try {
      const { records } = this.options;
      const book = await this.book.read();
      const parcels = await records.all<KnownParcel>("app_parcels");
      this.leftEarly = new Map(
        (await this.visits.leftEarly()).map(({ parcelId, leftEarly }) => [parcelId, leftEarly]),
      );
      this.view = { ...this.view, parcels };
      const time = await records.read<WorkTime>("app_state", TIME);
      this.update({
        ...this.placed(book),
        isRead: true,
        isCurrent: true,
        visits: await this.visits.allOpen(),
        grants: await this.core.grants.armed(),
        time: time ?? NOTHING_YET.time,
        notSent: this.core.status.getSnapshot().pendingCount,
      });
    } catch (error) {
      if (!(error instanceof OfflineError)) throw error;
      this.update({ isRead: true, isCurrent: false });
    }
  };

  private async loadWork(): Promise<void> {
    const { records, server } = this.options;
    const work = await server.jobs.work().catch((): Answer<Work> => ({ state: "UNKNOWN" }));
    if (work.state === "OK") {
      await this.keepOwnJobs(work.value.jobs).catch(() => undefined);
      await records.write("app_state", WORK, work).catch(() => undefined);
      await this.learn(work.value.jobs.flatMap(({ parcels }) => parcels)).catch(() => undefined);
      return this.update({ work });
    }
    const kept =
      work.state === "NO_NETWORK"
        ? await records.read<KnownWork>("app_state", WORK).catch(() => null)
        : null;
    this.update({ work: kept === null ? work : answered(kept.value, kept.asOfMs) });
  }

  /**
   * The server ends a job as soon as it hears of the code. The name and the place are still needed
   * until the parcel is out of the hand, also after a restart, and not longer.
   */
  private async keepOwnJobs(now: readonly Job[]): Promise<void> {
    const { records } = this.options;
    const { held, toGive } = await this.book.read();
    const inHand = new Set([...held, ...toGive].map(({ parcelId }) => parcelId));
    const isListed = (parcelId: string) =>
      now.some(({ parcels }) => parcels.some((one) => one.parcelId === parcelId));
    const before = await records.read<KnownWork>("app_state", WORK);
    const own = (await records.read<{ jobs: readonly Job[] }>("app_state", OWN_JOBS))?.jobs ?? [];
    const gone = [...(before?.value.jobs ?? []), ...own].filter(({ kind, parcels }) =>
      parcels.some(
        ({ parcelId }) => kind === "DELIVER" && inHand.has(parcelId) && !isListed(parcelId),
      ),
    );
    this.ownJobs = [...new Map(gone.map((job) => [job.id, job])).values()];
    await records.write("app_state", OWN_JOBS, { jobs: this.ownJobs });
  }

  /** Numbers stay readable on the phone after the job has left the list. */
  private learn(parcels: readonly JobParcel[]): Promise<void> {
    return this.options.records.within(async (tx) => {
      for (const { parcelId, trackingNumber } of parcels) {
        const known: KnownParcel = { parcelId, trackingNumber };
        await tx.put("app_parcels", parcelId, JSON.stringify(known));
      }
    });
  }

  private async loadShift(): Promise<void> {
    const shift = await this.server.shift.read().catch((): Answer<Shift> => ({ state: "UNKNOWN" }));
    this.update({ shift });
  }

  private jobParcels(): readonly JobParcel[] {
    const { work } = this.view;
    return work?.state === "OK" ? work.value.jobs.flatMap(({ parcels }) => parcels) : [];
  }

  private placed(book: Book) {
    const at = (custodies: readonly Custody[]) => custodies.map((custody) => this.heldOf(custody));
    return {
      held: at(book.held),
      unconfirmed: at(book.unconfirmed),
      refused: at(book.refused),
      toGive: at(book.toGive),
      stillHere: at(book.stillHere),
      given: at(book.given),
    };
  }

  private heldOf(custody: Custody): Held {
    const { parcelId } = custody;
    const job =
      this.jobOf(parcelId) ??
      this.ownJobs.find(({ parcels }) => parcels.some((one) => one.parcelId === parcelId)) ??
      null;
    const isDelivery = job?.kind === "DELIVER";
    const parcel = job?.parcels.find((one) => one.parcelId === parcelId);
    const leftEarly = this.leftEarly.get(parcelId);
    return {
      ...(leftEarly === undefined ? {} : { leftEarly }),
      custody,
      delivery: {
        person: isDelivery ? job.person : null,
        place: isDelivery ? job.place.name : null,
        directions: isDelivery ? job.place.directions : null,
        number: this.numberOf(parcelId),
      },
      size: parcel?.booked?.name ?? null,
      dueAtMs: isDelivery ? job.byMs : null,
      paysSeller: isDelivery && job.payToSeller !== null,
    };
  }

  private shown(line: Omit<ShownRecord, "number" | "person">): ShownRecord {
    const parcelId = line.event.payload["parcel_id"];
    const grantId = line.event.payload["grant_id"];
    const byGrant = this.view.grants.find(({ grant_id }) => grant_id === grantId)?.parcel_id;
    const id = typeof parcelId === "string" ? parcelId : (byGrant ?? null);
    const job = id === null ? null : this.jobOf(id);
    return { ...line, number: id === null ? null : this.numberOf(id), person: job?.person ?? null };
  }

  private update(change: Partial<DeskView>): void {
    this.view = { ...this.view, ...change };
    for (const listener of [...this.listeners]) listener();
  }
}
