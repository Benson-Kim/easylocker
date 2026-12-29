export type { CallResult } from "../offline/wire/payloads";
import type { CallResult, LeftBecause, Position, ToldStop } from "../offline/wire/payloads";
import { type AppRecords, allIn, readIn } from "./appRecords";
import type { VisitTerms } from "./ports";

export interface Call {
  readonly atMs: number;
  readonly result: CallResult;
}

/**
 * One stop at one place, kept from arrival to leaving. It survives the app being killed at any
 * step. It goes to the server inside the record that ends it, when the server can read that.
 */
export interface Visit {
  readonly id: string;
  readonly parcelId: string;
  readonly arrivedAtMs: number;
  readonly position: Position | null;
  readonly distanceM: number | null;
  readonly calls: readonly Call[];
  readonly claimedPaidAtMs: number | null;
  /** Why the rider left before the wait was over, while no record could say it. */
  readonly leftEarly?: EarlyReason;
  /** What the buyer said when they did not want it. The record itself only says that they refused. */
  readonly refusedBecause?: string;
  /** Kept until the record of this step is on disk, so that a repeat cannot write it twice. */
  readonly recordKey: string;
  readonly leftAtMs: number | null;
}

export type EarlyReason = LeftBecause;

/** Where a parcel goes and to whom, as the job says. */
export interface Door {
  readonly person: string;
  readonly name: string;
  readonly directions: string | null;
  readonly pin: Position | null;
}

/** What the visits of other parcels already say about where the rider stands now. */
export interface SharedStop {
  readonly id: string;
  /** Kept when it is the same person as well: nobody waits and calls twice at one door. */
  readonly arrivedAtMs: number | null;
  readonly calls: readonly Call[];
}

const ONE_STOP = { metres: 50, pauseMs: 30 * 60_000, stillThereMs: 5 * 60_000 } as const;

/** Until the server sends its own numbers. They are evidence for a person, never a verdict. */
export const VISIT_RULES: VisitTerms = {
  waitMs: 8 * 60_000,
  calls: 3,
  sellerAnswerMs: 15 * 60_000,
  nearM: 300,
};

export class Visits {
  constructor(private readonly records: AppRecords) {}

  /** The first arrival counts. Pressing twice, or coming back after a restart, changes nothing. */
  arrive(
    parcelId: string,
    seen: Pick<Visit, "arrivedAtMs" | "position" | "distanceM">,
    recordKey: string,
    doorOf: (parcelId: string) => Door | null = () => null,
  ): Promise<Visit> {
    return this.records.within(async (tx) => {
      const open = await readIn<Visit>(tx, "app_visits", parcelId);
      if (open !== null && open.leftAtMs === null) return open;
      const others = (await allIn<Visit>(tx, "app_visits")).filter(
        (other) => other.parcelId !== parcelId,
      );
      const stop = sharedStop(seen, doorOf(parcelId), others, doorOf);
      const visit: Visit = {
        id: stop?.id ?? recordKey,
        parcelId,
        ...seen,
        arrivedAtMs: stop?.arrivedAtMs ?? seen.arrivedAtMs,
        calls: stop?.calls ?? [],
        claimedPaidAtMs: null,
        recordKey,
        leftAtMs: null,
      };
      await tx.put("app_visits", parcelId, JSON.stringify(visit));
      for (const other of others.filter((one) => isOver(one, seen.arrivedAtMs))) {
        await tx.put("app_visits", other.parcelId, JSON.stringify({ ...other, position: null }));
      }
      return visit;
    });
  }

  async open(parcelId: string): Promise<Visit | null> {
    const visit = await this.records.read<Visit>("app_visits", parcelId);
    return visit?.leftAtMs === null ? visit : null;
  }

  async allOpen(): Promise<readonly Visit[]> {
    const visits = await this.records.within((tx) => allIn<Visit>(tx, "app_visits"));
    return visits.filter(({ leftAtMs }) => leftAtMs === null);
  }

  called(parcelId: string, call: Call): Promise<Visit | null> {
    return this.change(parcelId, (visit) => ({ ...visit, calls: [...visit.calls, call] }));
  }

  /** The first time counts, because the seller's fifteen minutes run from it. */
  claimedPaid(parcelId: string, atMs: number): Promise<Visit | null> {
    return this.change(parcelId, (visit) => ({
      ...visit,
      claimedPaidAtMs: visit.claimedPaidAtMs ?? atMs,
    }));
  }

  /** `undo` takes back an arrival at the wrong place. */
  leave(
    parcelId: string,
    atMs: number,
    why: Pick<Visit, "leftEarly" | "refusedBecause"> = {},
  ): Promise<Visit | null> {
    return this.change(parcelId, (visit) => ({ ...visit, ...why, leftAtMs: atMs }));
  }

  /** Visits that ended without any record of the parcel, so that the list can still say why. */
  async leftEarly(): Promise<readonly Visit[]> {
    const visits = await this.records.within((tx) => allIn<Visit>(tx, "app_visits"));
    return visits.filter(({ leftAtMs, leftEarly }) => leftAtMs !== null && leftEarly !== undefined);
  }

  private change(parcelId: string, how: (visit: Visit) => Visit): Promise<Visit | null> {
    return this.records.within(async (tx) => {
      const visit = await readIn<Visit>(tx, "app_visits", parcelId);
      if (visit === null || visit.leftAtMs !== null) return null;
      const next = how(visit);
      await tx.put("app_visits", parcelId, JSON.stringify(next));
      return next;
    });
  }
}

/** Then where it was matters to nobody on this phone. What was recorded has it already. */
const isOver = ({ leftAtMs, position }: Visit, nowMs: number) =>
  position !== null && leftAtMs !== null && nowMs - leftAtMs > ONE_STOP.pauseMs;

/**
 * One stop is one visit, however many parcels it is for. The server decides about the pay by the
 * places; this only says what the phone knows, so that nobody has to be asked.
 */
export function sharedStop(
  here: Pick<Visit, "arrivedAtMs" | "position">,
  door: Door | null,
  others: readonly Visit[],
  doorOf: (parcelId: string) => Door | null,
): SharedStop | null {
  const pauseMs = ({ leftAtMs }: Visit) =>
    Math.max(0, here.arrivedAtMs - (leftAtMs ?? here.arrivedAtMs));
  const [last] = others
    .filter((other) => other.arrivedAtMs <= here.arrivedAtMs && pauseMs(other) <= ONE_STOP.pauseMs)
    .filter((other) => isOnePlace(here.position, door, other.position, doorOf(other.parcelId)))
    .sort((a, b) => b.arrivedAtMs - a.arrivedAtMs);
  if (last === undefined) return null;
  const isSamePerson = door !== null && doorOf(last.parcelId)?.person === door.person;
  const isStillThere = isSamePerson && pauseMs(last) <= ONE_STOP.stillThereMs;
  return isStillThere
    ? { id: last.id, arrivedAtMs: last.arrivedAtMs, calls: last.calls }
    : { id: last.id, arrivedAtMs: null, calls: [] };
}

function isOnePlace(
  here: Position | null,
  door: Door | null,
  there: Position | null,
  other: Door | null,
): boolean {
  const isClose = (a: Position, b: Position) => metresBetween(a, b) <= ONE_STOP.metres;
  if (door !== null && other !== null) {
    if (door.pin !== null && other.pin !== null) return isClose(door.pin, other.pin);
    const isSaidAlike = door.name === other.name && door.directions === other.directions;
    if (isSaidAlike && door.directions !== null) return true;
  }
  if (here === null || there === null) return false;
  const isSharp = here.accuracy_m <= ONE_STOP.metres && there.accuracy_m <= ONE_STOP.metres;
  return isSharp && isClose(here, there);
}

export function toldStop(
  visit: Visit,
  waitedMs: number,
  hasNumber: boolean,
  because: EarlyReason | null,
): ToldStop {
  return {
    id: visit.id,
    arrived_at_ms: visit.arrivedAtMs,
    waited_ms: Math.round(waitedMs),
    has_number: hasNumber,
    calls: visit.calls.map(({ atMs, result }) => ({ at_ms: atMs, result })),
    left_because: because,
    position: visit.position,
    distance_to_place_m: visit.distanceM,
    evidence_refs: [],
  };
}

/**
 * How long the rider has waited. The wall clock is read once, when the screen opens; after that
 * only elapsed time counts, so midnight and a corrected clock change nothing.
 */
export class WaitMeter {
  private readonly beforeMs: number;

  constructor(
    sinceMs: number,
    nowMs: number,
    private readonly elapsedMs: () => number,
    private readonly startedAt = elapsedMs(),
  ) {
    this.beforeMs = Math.max(0, nowMs - sinceMs);
  }

  read(): number {
    return this.beforeMs + Math.max(0, this.elapsedMs() - this.startedAt);
  }
}

/** Calls count only for a rider who was given a number to call. The wait counts for everyone. */
export function mayRecordNobodyAnswered(
  waitedMs: number,
  calls: readonly Call[],
  canCall: boolean,
  terms: VisitTerms = VISIT_RULES,
): boolean {
  return waitedMs >= terms.waitMs && (!canCall || calls.length >= terms.calls);
}

/** As the server measures it: the phone's own doubt about where it is counts for the rider. */
export function isFarFrom(
  { distanceM, position }: Pick<Visit, "distanceM" | "position">,
  terms: VisitTerms,
): boolean {
  return distanceM !== null && distanceM - (position?.accuracy_m ?? 0) > terms.nearM;
}

const EARTH_M = 6_371_000;
const radians = (e7: number) => (e7 / 10_000_000) * (Math.PI / 180);

export function metresBetween(a: Position, b: Position): number {
  const [lat1, lat2] = [radians(a.lat_e7), radians(b.lat_e7)];
  const dLat = lat2 - lat1;
  const dLon = radians(b.lon_e7 - a.lon_e7);
  const h = Math.sin(dLat / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLon / 2) ** 2;
  return Math.round(2 * EARTH_M * Math.asin(Math.min(1, Math.sqrt(h))));
}
