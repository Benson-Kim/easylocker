import { type DeskOptions, NOTHING_READ, WorkDesk, type WorkView } from "../app/desk";
import type { Held } from "../screens/home";
import type { WorkTime } from "../screens/me";
import type { KnownParcel } from "../server/fetchCodes";
import type { Person } from "../server/session";
import { type Answer, answered } from "../work/answer";
import type { Book, Custody } from "../work/parcelBook";
import type {
  Job,
  JobParcel,
  KeptVisit,
  Shift,
  Trip,
  VisitsPort,
  VisitTerms,
  Work,
} from "../work/ports";
import { type Day, dayOf, type SeenTrip, seenNow, tripNews, type TripNews } from "./trips";
import type { DeviceEvent } from "../offline/wire/deviceEvent";
import { REFUSED_AT_THE_DOOR, type StopReason, WHOLE_STOP } from "../offline/wire/payloads";
import { type HowRefused, REFUSED_AS, type RefusalWords } from "../work/refusals";
import {
  type Door,
  type EarlyReason,
  toldStop,
  type Visit,
  VISIT_RULES,
  Visits,
} from "../work/visits";

export interface RiderView extends WorkView {
  readonly held: readonly Held[];
  readonly unconfirmed: readonly Held[];
  readonly refused: readonly Held[];
  readonly toGive: readonly Held[];
  readonly stillHere: readonly Held[];
  readonly given: readonly Held[];
  readonly visits: readonly Visit[];
  /** What the server keeps of earlier stops. Null until somebody opened that page. */
  readonly keptVisits: Answer<readonly KeptVisit[]> | null;
  readonly visitTerms: VisitTerms;
  /** The server can read a whole stop, also one that the rider broke off. */
  readonly tellsStops: boolean;
  /** The server hears a refusal as one, with how the rider heard it. */
  readonly tellsRefusals: boolean;
  readonly work: Answer<Work> | null;
  readonly shift: Answer<Shift> | null;
  readonly time: WorkTime;
  /** Null while no trips are planned for this rider. */
  readonly day: Day | null;
  readonly tripNews: readonly TripNews[];
}

export interface Refusal {
  readonly said: RefusalWords;
  readonly how: HowRefused;
}

const NOTHING_YET: RiderView = {
  ...NOTHING_READ,
  held: [],
  unconfirmed: [],
  toGive: [],
  refused: [],
  stillHere: [],
  given: [],
  visits: [],
  keptVisits: null,
  visitTerms: VISIT_RULES,
  tellsStops: false,
  tellsRefusals: false,
  work: null,
  shift: null,
  time: { startedAtMs: null, breakSinceMs: null },
  day: null,
  tripNews: [],
};

const TIME = "work_time";
const WORK = "work";
const OWN_JOBS = "own_jobs";
const TRIPS_SEEN = "trips_seen";
const KEPT_VISITS = "kept_visits";
const VISIT_TERMS = "visit_terms";
const TERMS_LAST_MS = 60 * 60_000;

type Known<Value> = Extract<Answer<Value>, { readonly state: "OK" }>;
type KnownWork = Known<Work>;

export class RiderDesk extends WorkDesk<RiderView> {
  readonly rider: Person;
  readonly visits: Visits;
  /** Jobs that left the list while the parcel is still in this person's hand. */
  private ownJobs: readonly Job[] = [];
  private leftEarly: ReadonlyMap<string, EarlyReason | undefined> = new Map();

  constructor(options: DeskOptions & { readonly rider: Person }) {
    super(options, { kind: "RIDER", id: options.rider.id }, NOTHING_YET);
    this.rider = options.rider;
    this.visits = new Visits(options.records);
  }

  /**
   * Why the parcel stays with the rider, on the record. An earlier server hears the reason alone,
   * and nothing at all when it does not know the reason: then this says null.
   */
  async couldNot(stop: {
    readonly parcelId: string;
    readonly reason: StopReason;
    readonly visit: Visit | null;
    readonly waitedMs: number;
    readonly hasNumber: boolean;
    readonly because?: EarlyReason;
    readonly refused?: Refusal | undefined;
    readonly idempotencyKey: string;
  }): Promise<DeviceEvent | null> {
    const { parcelId, reason, idempotencyKey, because = null } = stop;
    const about = {
      parcel_id: parcelId,
      leg_id: this.grantFor(parcelId, "HANDOVER")?.leg_id ?? null,
      reason,
    };
    const visit = stop.visit ?? this.passingBy(parcelId, idempotencyKey);
    if (stop.refused !== undefined && (await this.core.serverReads(REFUSED_AT_THE_DOOR))) {
      const { said, how } = stop.refused;
      const seen = toldStop(visit, stop.waitedMs, stop.hasNumber, null);
      const payload = {
        parcel_id: parcelId,
        reason: REFUSED_AS[said],
        visit: { ...seen, met: how === "MET" },
      };
      return this.record({ kind: "RECIPIENT_REFUSED", payload, idempotencyKey });
    }
    const isWhole = await this.core.serverReads(WHOLE_STOP);
    if (!isWhole && (reason === "LEFT_EARLY" || reason === "PAYMENT_NOT_ANSWERED")) return null;
    const told = isWhole ? { visit: toldStop(visit, stop.waitedMs, stop.hasNumber, because) } : {};
    return this.record({ kind: "ATTEMPT_FAILED", payload: { ...about, ...told }, idempotencyKey });
  }

  /** Danger before the rider ever pressed that they were there. */
  private passingBy(parcelId: string, key: string): Visit {
    return {
      id: key,
      parcelId,
      arrivedAtMs: this.options.clock.nowMs(),
      position: null,
      distanceM: null,
      calls: [],
      claimedPaidAtMs: null,
      recordKey: key,
      leftAtMs: null,
    };
  }

  async keepTime(time: WorkTime): Promise<void> {
    await this.options.records.write("app_state", TIME, time);
    await this.refresh();
  }

  hasJob(jobId: string): boolean {
    const { work } = this.view;
    return work?.state === "OK" && work.value.jobs.some(({ id }) => id === jobId);
  }

  jobOf(parcelId: string): Job | null {
    const { work } = this.view;
    if (work?.state !== "OK") return null;
    return (
      work.value.jobs.find(({ parcels }) => parcels.some((one) => one.parcelId === parcelId)) ??
      null
    );
  }

  doorOf(parcelId: string): Door | null {
    const job =
      this.jobOf(parcelId) ??
      this.ownJobs.find(({ parcels }) => parcels.some((one) => one.parcelId === parcelId));
    if (job === undefined || job === null) return null;
    const { name, directions, pin } = job.place;
    return { person: job.person, name, directions, pin: pin?.position ?? null };
  }

  protected async readOwn(book: Book): Promise<Partial<RiderView>> {
    this.leftEarly = new Map(
      (await this.visits.leftEarly()).map(({ parcelId, leftEarly }) => [parcelId, leftEarly]),
    );
    const { records } = this.options;
    const time = await records.read<WorkTime>("app_state", TIME);
    const terms = await records.read<Known<VisitTerms>>("app_state", VISIT_TERMS);
    return {
      ...(await this.trips(book)),
      ...this.placed(book),
      visits: await this.visits.allOpen(),
      tellsStops: await this.core.serverReads(WHOLE_STOP),
      tellsRefusals: await this.core.serverReads(REFUSED_AT_THE_DOOR),
      visitTerms: terms?.value ?? this.view.visitTerms,
      time: time ?? NOTHING_YET.time,
    };
  }

  private async trips(book: Book): Promise<Pick<RiderView, "day" | "tripNews">> {
    const { work } = this.view;
    const trips = work?.state === "OK" ? work.value.trips : undefined;
    if (trips === undefined) return { day: null, tripNews: [] };
    const { records } = this.options;
    const kept = await records.read<{ seen: readonly SeenTrip[] }>("app_state", TRIPS_SEEN);
    if (kept === null) await this.keepSeen(trips);
    const isIn = (list: readonly Custody[]) => (parcelId: string) =>
      list.some((one) => one.parcelId === parcelId);
    const gone = [...book.given, ...book.unconfirmed];
    const news = tripNews(kept?.seen ?? null, trips, isIn(book.held), isIn(gone));
    const phone = { held: book.held, toGive: book.toGive, gone };
    return { day: trips.length === 0 ? null : dayOf(trips, phone), tripNews: news };
  }

  /** The rider has read what changed. Until then it is said on Today, also after a restart. */
  async readTripNews(): Promise<void> {
    const { work } = this.view;
    if (work?.state === "OK") await this.keepSeen(work.value.trips ?? []);
    await this.refresh();
  }

  private keepSeen(trips: readonly Trip[]): Promise<void> {
    return this.options.records.write("app_state", TRIPS_SEEN, { seen: seenNow(trips) });
  }

  protected async loadOwn(): Promise<void> {
    await Promise.all([this.loadWork(), this.loadShift(), this.loadTerms()]);
  }

  /** What the server has of this rider's visits. Without network it is what it last said. */
  async readVisits(): Promise<void> {
    const { records } = this.options;
    const kept = await records
      .read<Known<readonly KeptVisit[]>>("app_state", KEPT_VISITS)
      .catch(() => null);
    if (kept !== null && this.view.keptVisits === null) this.update({ keptVisits: kept });
    const now = await this.visitServer
      .list()
      .catch((): Answer<readonly KeptVisit[]> => ({ state: "UNKNOWN" }));
    if (now.state === "OK") {
      await records.write("app_state", KEPT_VISITS, now).catch(() => undefined);
    }
    this.update({ keptVisits: now.state === "NO_NETWORK" ? (kept ?? now) : now });
  }

  private get visitServer(): VisitsPort {
    return this.server.visits ?? this.options.visitServer;
  }

  private async loadTerms(): Promise<void> {
    const { records, clock } = this.options;
    const kept = await records.read<Known<VisitTerms>>("app_state", VISIT_TERMS).catch(() => null);
    if (kept !== null && Math.abs(clock.nowMs() - kept.asOfMs) < TERMS_LAST_MS) return;
    const terms = await this.visitServer.terms().catch(() => null);
    if (terms?.state !== "OK") return;
    await records.write("app_state", VISIT_TERMS, terms).catch(() => undefined);
    this.update({ visitTerms: terms.value });
  }

  protected personOf(parcelId: string): string | null {
    return this.jobOf(parcelId)?.person ?? null;
  }

  protected listedNumbers(): readonly KnownParcel[] {
    const { work } = this.view;
    return work?.state === "OK" ? this.partsOf(work.value) : [];
  }

  private async loadWork(): Promise<void> {
    const { records, server } = this.options;
    const work = await server.jobs.work().catch((): Answer<Work> => ({ state: "UNKNOWN" }));
    if (work.state === "OK") {
      await this.keepOwnJobs(work.value.jobs).catch(() => undefined);
      await records.write("app_state", WORK, work).catch(() => undefined);
      await this.learn(this.partsOf(work.value)).catch(() => undefined);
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

  private partsOf({ jobs, trips = [] }: Work): readonly KnownParcel[] {
    const stops = trips.flatMap((trip) => trip.stops);
    return [...jobs, ...stops].flatMap(({ parcels }) => parcels);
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
}
