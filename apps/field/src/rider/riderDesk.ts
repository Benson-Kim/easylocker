import { type DeskOptions, NOTHING_READ, WorkDesk, type WorkView } from "../app/desk";
import type { Held } from "../screens/home";
import type { WorkTime } from "../screens/me";
import type { KnownParcel } from "../server/fetchCodes";
import type { Person } from "../server/session";
import { type Answer, answered } from "../work/answer";
import type { Book, Custody } from "../work/parcelBook";
import type { Job, JobParcel, Shift, Work } from "../work/ports";
import { type EarlyReason, type Visit, Visits } from "../work/visits";

export interface RiderView extends WorkView {
  readonly held: readonly Held[];
  readonly unconfirmed: readonly Held[];
  readonly refused: readonly Held[];
  readonly toGive: readonly Held[];
  readonly stillHere: readonly Held[];
  readonly given: readonly Held[];
  readonly visits: readonly Visit[];
  readonly work: Answer<Work> | null;
  readonly shift: Answer<Shift> | null;
  readonly time: WorkTime;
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
  work: null,
  shift: null,
  time: { startedAtMs: null, breakSinceMs: null },
};

const TIME = "work_time";
const WORK = "work";
const OWN_JOBS = "own_jobs";

type KnownWork = Extract<Answer<Work>, { readonly state: "OK" }>;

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

  async keepTime(time: WorkTime): Promise<void> {
    await this.options.records.write("app_state", TIME, time);
    await this.refresh();
  }

  jobOf(parcelId: string): Job | null {
    const { work } = this.view;
    if (work?.state !== "OK") return null;
    return (
      work.value.jobs.find(({ parcels }) => parcels.some((one) => one.parcelId === parcelId)) ??
      null
    );
  }

  protected async readOwn(book: Book): Promise<Partial<RiderView>> {
    this.leftEarly = new Map(
      (await this.visits.leftEarly()).map(({ parcelId, leftEarly }) => [parcelId, leftEarly]),
    );
    const time = await this.options.records.read<WorkTime>("app_state", TIME);
    return {
      ...this.placed(book),
      visits: await this.visits.allOpen(),
      time: time ?? NOTHING_YET.time,
    };
  }

  protected async loadOwn(): Promise<void> {
    await Promise.all([this.loadWork(), this.loadShift()]);
  }

  protected personOf(parcelId: string): string | null {
    return this.jobOf(parcelId)?.person ?? null;
  }

  protected listedNumbers(): readonly KnownParcel[] {
    return this.jobParcels();
  }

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
