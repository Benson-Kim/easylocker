import type { CodeEntry } from "@easylocker/rules";

import type { CodeResult } from "../offline/codeDesk";
import { OfflineError } from "../offline/errors";
import type { FieldCore } from "../offline/fieldCore";
import type { Clock } from "../offline/ports";
import type { FieldRecord, RecordableKind } from "../offline/recorder";
import type { DeviceEvent } from "../offline/wire/deviceEvent";
import type { GrantRecord } from "../offline/wire/grantBatch";
import type { HolderRef } from "../offline/wire/holder";
import { type Circumstances, NO_CIRCUMSTANCES, type TakenBy } from "../offline/wire/payloads";
import type { Phone } from "../phone/ports";
import type { ShownRecord } from "../screens/records";
import { type CodesAnswer, type KnownParcel, MUST_STAY } from "../server/fetchCodes";
import type { AskedAgain } from "../server/askAgain";
import type { HandInAnswer } from "../server/handInLeft";
import type { AppRecords } from "../work/appRecords";
import {
  type Asking,
  type Book,
  type Change,
  type Custody,
  ParcelBook,
  recordLines,
} from "../work/parcelBook";
import type { ServerWork, VisitsPort } from "../work/ports";
import type { RecordState } from "../work/recordState";
import type { ShopPort } from "../work/shopPorts";
import type { Ticket } from "../work/ticket";

export type Grant = Omit<GrantRecord, "verifier">;

interface Placed {
  readonly custody: Custody;
}

/** What every screen may read, whoever the phone speaks for. */
export interface WorkView {
  readonly isRead: boolean;
  /** False when the phone could not read its own store, so what is shown may be old. */
  readonly isCurrent: boolean;
  readonly held: readonly Placed[];
  readonly unconfirmed: readonly Placed[];
  readonly toGive: readonly Placed[];
  readonly grants: readonly Grant[];
  readonly parcels: readonly KnownParcel[];
  readonly codes: CodesAnswer | null;
  readonly handIn: HandInAnswer | null;
  readonly notSent: number;
  /** What became of the last record about each parcel. */
  readonly answers: ReadonlyMap<string, RecordState>;
  /** Where the server has a parcel somewhere else than this phone's own records say. */
  readonly changes: readonly Change[];
  /** Our office stopped these. They stay with whoever has them until they are gone from here. */
  readonly mustStay: ReadonlySet<string>;
}

export const NOTHING_READ: WorkView = {
  isRead: false,
  isCurrent: true,
  held: [],
  unconfirmed: [],
  toGive: [],
  grants: [],
  parcels: [],
  codes: null,
  handIn: null,
  notSent: 0,
  answers: new Map(),
  changes: [],
  mustStay: new Set(),
};

export interface DeskOptions {
  readonly core: FieldCore;
  readonly deviceId: string;
  readonly records: AppRecords;
  readonly server: ServerWork;
  /** What the server that this build names can do for one shop. */
  readonly shopServer: (placeId: string) => ShopPort;
  /** What the server that this build names keeps of the visits of whoever is signed in. */
  readonly visitServer: VisitsPort;
  readonly phone: Pick<Phone, "battery" | "isOnline" | "onNetwork" | "onFront">;
  readonly clock: Clock;
  readonly fetchCodes: () => Promise<CodesAnswer>;
  readonly handInLeft: () => Promise<HandInAnswer>;
  /** Asks what became of the records, when it is time to or when somebody wants to know now. */
  readonly askAgain: (asking: Asking, isWanted: boolean) => Promise<AskedAgain>;
}

export type Met = Ticket["from"];
export type Other = Pick<Ticket, "from" | "handoverId">;

const MET = "met";
const MOST_MET = 12;
const holderOf = ({ kind, id }: HolderRef): HolderRef => ({ kind, id });

/** Joins the phone's own records with what the server last said, and tells the screens. */
export abstract class WorkDesk<View extends WorkView = WorkView> {
  readonly core: FieldCore;
  readonly deviceId: string;
  readonly server: ServerWork;
  protected readonly book: ParcelBook;
  private readonly listeners = new Set<() => void>();
  private waking: Promise<void> | null = null;
  private isAskedAgain = false;
  private isWanted = false;
  private asking: Asking = { openSinceMs: null, inDoubt: null, logs: [] };

  constructor(
    protected readonly options: DeskOptions,
    /** Who this phone speaks for. */
    readonly me: HolderRef,
    protected view: View,
  ) {
    this.core = options.core;
    this.deviceId = options.deviceId;
    this.server = options.server;
    this.book = new ParcelBook(options.records, options.core.log, me);
  }

  /** What is only true for this kind of phone, read again after every change. */
  protected abstract readOwn(book: Book): Promise<Partial<View>>;
  /** What only the server can say. Called after sending. */
  protected abstract loadOwn(): Promise<void>;
  protected abstract personOf(parcelId: string): string | null;
  /** A number that a job or a list gave, for a parcel without a code on this phone. */
  protected abstract listedNumbers(): readonly KnownParcel[];

  readonly getView = (): View => this.view;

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

  /**
   * Send, then fetch what the server has for this phone. A call during a run gets one more run
   * after it: whatever was recorded meanwhile may have missed the sending of the first.
   */
  wake(): Promise<void> {
    this.isAskedAgain = true;
    this.waking ??= this.untilNobodyAsks().finally(() => {
      this.waking = null;
    });
    return this.waking;
  }

  /** Somebody pressed to hear what became of the records, so it is not put off. */
  wakeNow(): Promise<void> {
    this.isWanted = true;
    return this.wake();
  }

  /** While the app stays open: what the clock changed, and what became of the records. */
  async lookAgain(): Promise<void> {
    await this.core.status.refresh();
    if (this.waking !== null || !this.options.phone.isOnline()) return;
    const answer = await this.options.askAgain(this.asking, false).catch(() => null);
    if (answer === "HEARD") await this.refresh();
  }

  private async untilNobodyAsks(): Promise<void> {
    while (this.isAskedAgain) {
      this.isAskedAgain = false;
      await this.sendAndFetch();
    }
  }

  private async sendAndFetch(): Promise<void> {
    await this.refresh();
    if (this.options.phone.isOnline()) {
      await this.core.sync().catch(() => undefined);
      await this.refresh();
      const isWanted = this.isWanted;
      this.isWanted = false;
      await this.options.askAgain(this.asking, isWanted).catch(() => undefined);
      const codes = await this.options.fetchCodes().catch(() => "REFUSED" as const);
      const handIn = await this.options.handInLeft().catch(() => "NO_NETWORK" as const);
      this.update({ codes, handIn } as Partial<View>);
      await this.core.status.refresh();
    }
    await this.loadOwn();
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
    takenBy: TakenBy | null = null,
  ): Promise<{ readonly result: CodeResult; readonly triesLeft: number | null }> {
    try {
      const result = await this.core.checkCode({
        grantId,
        entry,
        idempotencyKey,
        circumstances,
        takenBy,
      });
      return { result, triesLeft: await this.core.grants.triesLeft(grantId) };
    } finally {
      await this.refresh();
      void this.wake();
    }
  }

  /**
   * Puts one parcel of a hand-off between a rider and a shop on record. The record of whoever
   * takes it is complete by itself; the other one carries the same number and confirms it.
   */
  async takeIn(parcel: KnownParcel, other: Other, key: string): Promise<void> {
    await this.learn([parcel]);
    await this.remember(other.from);
    await this.move(parcel.parcelId, holderOf(other.from), this.me, other.handoverId, key);
  }

  /** The other side has it on record, or says so. Until the server has heard both, it is open. */
  async giveTo(parcel: KnownParcel, other: Other, key: string): Promise<void> {
    await this.remember(other.from);
    await this.move(parcel.parcelId, this.me, holderOf(other.from), other.handoverId, key);
  }

  /** Everyone this phone has met at a hand-off, the last one first. */
  async met(): Promise<readonly Met[]> {
    return (await this.options.records.read<{ met: readonly Met[] }>("app_state", MET))?.met ?? [];
  }

  private async remember({ kind, id, name }: Met): Promise<void> {
    const others = (await this.met()).filter((one) => one.id !== id);
    const met = [{ kind, id, name }, ...others].slice(0, MOST_MET);
    await this.options.records.write("app_state", MET, { met });
  }

  private async move(
    parcelId: string,
    from: HolderRef,
    to: HolderRef,
    handoverId: string,
    idempotencyKey: string,
  ): Promise<void> {
    await this.record({
      kind: "TRANSFER",
      idempotencyKey,
      payload: {
        ...NO_CIRCUMSTANCES,
        parcel_id: parcelId,
        leg_id: null,
        from_holder: from,
        to_holder: to,
        handover_id: handoverId,
        grant_id: null,
      },
    });
  }

  /** Only on this phone, which recorded the hand-over, and only shortly after it. */
  async putBack(parcelId: string, idempotencyKey: string): Promise<void> {
    await this.record({
      kind: "PUT_BACK",
      idempotencyKey,
      payload: {
        ...NO_CIRCUMSTANCES,
        parcel_id: parcelId,
        leg_id: null,
        from_holder: { kind: "RECIPIENT", id: parcelId },
        to_holder: this.me,
        handover_id: this.newKey(),
        grant_id: null,
        item_inside: true,
      },
    });
  }

  async gave(parcelId: string): Promise<void> {
    await this.book.gave(parcelId, this.options.clock.nowMs());
    await this.refresh();
  }

  /** Somebody has read that a parcel is somewhere else than this phone thought. */
  async readChange(parcelId: string): Promise<void> {
    await this.book.readChange(parcelId);
    await this.refresh();
  }

  async stillHave(parcelId: string): Promise<void> {
    await this.book.stillHave(parcelId, this.options.clock.nowMs());
    await this.refresh();
  }

  async lines(limit: number) {
    const { lines, hasOlder } = await recordLines(this.core.log, this.options.records, limit);
    return { lines: await Promise.all(lines.map((line) => this.shown(line))), hasOlder };
  }

  grantFor(parcelId: string, purpose: Grant["purpose"]): Grant | null {
    return (
      this.view.grants.find((grant) => grant.parcel_id === parcelId && grant.purpose === purpose) ??
      null
    );
  }

  parcelIdOf(trackingNumber: string): string | null {
    const isIt = (one: KnownParcel) => one.trackingNumber === trackingNumber;
    return [...this.listedNumbers(), ...this.view.parcels].find(isIt)?.parcelId ?? null;
  }

  numberOf(parcelId: string): string | null {
    const isIt = (one: KnownParcel) => one.parcelId === parcelId;
    return [...this.view.parcels, ...this.listedNumbers()].find(isIt)?.trackingNumber ?? null;
  }

  readonly refresh = async (): Promise<void> => {
    try {
      const { records } = this.options;
      const book = await this.book.read();
      const parcels = await records.all<KnownParcel>("app_parcels");
      const grants = await this.core.grants.armed();
      const kept = await records.read<{ parcels: readonly KnownParcel[] }>("app_state", MUST_STAY);
      const mustStay = new Set(
        kept?.parcels
          .map(({ parcelId }) => parcelId)
          .filter((parcelId) => !book.released.has(parcelId)),
      );
      this.view = { ...this.view, parcels, grants, mustStay };
      const own = await this.readOwn(book);
      const { pendingCount: notSent } = this.core.status.getSnapshot();
      const { answers, changes } = book;
      this.asking = book.asking;
      this.update({
        ...own,
        answers,
        changes,
        isRead: true,
        isCurrent: true,
        notSent,
      } as Partial<View>);
    } catch (error) {
      if (!(error instanceof OfflineError)) throw error;
      this.update({ isRead: true, isCurrent: false } as Partial<View>);
    }
  };

  /** Numbers stay readable on the phone after a job or a list has dropped the parcel. */
  protected learn(parcels: readonly KnownParcel[]): Promise<void> {
    return this.options.records.within(async (tx) => {
      for (const { parcelId, trackingNumber } of parcels) {
        const known: KnownParcel = { parcelId, trackingNumber };
        await tx.put("app_parcels", parcelId, JSON.stringify(known));
      }
    });
  }

  protected async shown(line: Omit<ShownRecord, "number" | "person">): Promise<ShownRecord> {
    const parcelId = line.event.payload["parcel_id"];
    const grantId = line.event.payload["grant_id"];
    const byGrant = this.view.grants.find(({ grant_id }) => grant_id === grantId)?.parcel_id;
    const id = typeof parcelId === "string" ? parcelId : (byGrant ?? null);
    return {
      ...line,
      number: id === null ? null : this.numberOf(id),
      person: id === null ? null : this.personOf(id),
    };
  }

  protected update(change: Partial<View>): void {
    this.view = { ...this.view, ...change };
    for (const listener of [...this.listeners]) listener();
  }
}
