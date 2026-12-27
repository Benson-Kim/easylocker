import { type Custody, isBack } from "../work/parcelBook";
import type { Trip, TripStop } from "../work/ports";

/** Where one parcel of a trip is, as the phone's own records say. */
type Where =
  | { readonly at: "HUB" | "WITH_ME" | "GONE" }
  | { readonly at: "TRIED"; readonly atMs: number; readonly reason: string };

export interface StopNow extends TripStop {
  readonly state: "TO_LOAD" | "OPEN" | "TRIED" | "DONE";
  readonly tried: { readonly atMs: number; readonly reason: string } | null;
}

export interface TripNow extends Omit<Trip, "stops"> {
  /**
   * `BRING_BACK`: nothing is left to do on the road, and something of it is still in the bag.
   * A trip is never ended by a press: it is over when its parcels are.
   */
  readonly state: "TO_LOAD" | "UNDER_WAY" | "BRING_BACK" | "DONE" | "CANCELLED";
  readonly stops: readonly StopNow[];
  readonly parcels: number;
  readonly toLoad: readonly string[];
}

export interface Day {
  readonly trips: readonly TripNow[];
  readonly current: TripNow | null;
  readonly next: TripNow | null;
  /** In the bag, and on no trip that is still being ridden. */
  readonly leftOver: readonly string[];
}

export interface OnPhone {
  readonly held: readonly Custody[];
  /** The code was right and it is still in the hand. */
  readonly toGive: readonly Custody[];
  readonly gone: readonly Custody[];
}

/** The buyer had it and gave it back. */
export const CAME_BACK = "CAME_BACK";

const HUB: Where = { at: "HUB" };

export function dayOf(trips: readonly Trip[], phone: OnPhone): Day {
  const where = new Map<string, Where>();
  for (const { parcelId } of phone.gone) where.set(parcelId, { at: "GONE" });
  for (const { parcelId } of phone.toGive) where.set(parcelId, { at: "WITH_ME" });
  for (const custody of phone.held) {
    const { lastTry, takenAtMs } = custody;
    const tried = isBack(custody) ? { atMs: takenAtMs, reason: CAME_BACK } : lastTry;
    where.set(custody.parcelId, tried === null ? { at: "WITH_ME" } : { at: "TRIED", ...tried });
  }
  const now = [...trips]
    .sort((a, b) => a.number - b.number)
    .map((trip) => tripNow(trip, (parcelId) => where.get(parcelId) ?? HUB));
  const current = now.find(({ state }) => state === "UNDER_WAY") ?? null;
  const next = now.find(({ state }) => state === "TO_LOAD") ?? null;
  const ridden = new Set(
    current?.stops.flatMap(({ parcels }) => parcels.map(({ parcelId }) => parcelId)),
  );
  return {
    trips: now,
    current,
    next,
    leftOver: phone.held.map(({ parcelId }) => parcelId).filter((id) => !ridden.has(id)),
  };
}

function tripNow(trip: Trip, where: (parcelId: string) => Where): TripNow {
  const stops = trip.stops.map((stop) => stopNow(stop, where));
  const states = stops.map(({ state }) => state);
  const ids = trip.stops.flatMap(({ parcels }) => parcels.map(({ parcelId }) => parcelId));
  /** A trip whose stops were all moved to others has nothing to load. */
  const isBegun = states.length === 0 || states.some((state) => state !== "TO_LOAD");
  return {
    ...trip,
    stops,
    parcels: ids.length,
    toLoad: stops
      .filter(({ isDone }) => !isDone)
      .flatMap(({ parcels }) => parcels.map(({ parcelId }) => parcelId))
      .filter((parcelId) => where(parcelId).at === "HUB"),
    state: trip.isCancelled
      ? "CANCELLED"
      : !isBegun
        ? "TO_LOAD"
        : states.includes("OPEN")
          ? "UNDER_WAY"
          : states.includes("TRIED")
            ? "BRING_BACK"
            : "DONE",
  };
}

function stopNow(stop: TripStop, where: (parcelId: string) => Where): StopNow {
  const all = stop.parcels.map(({ parcelId }) => where(parcelId));
  const tried = all.find((one) => one.at === "TRIED");
  const isHere = (at: Where["at"]) => all.some((one) => one.at === at);
  const state = isHere("WITH_ME")
    ? "OPEN"
    : tried !== undefined
      ? "TRIED"
      : stop.isDone || !isHere("HUB")
        ? "DONE"
        : "TO_LOAD";
  const last = state === "TRIED" && tried?.at === "TRIED" ? tried : null;
  return {
    ...stop,
    state,
    tried: last === null ? null : { atMs: last.atMs, reason: last.reason },
  };
}

/** What the rider has been shown of a trip. */
export interface SeenTrip {
  readonly id: string;
  readonly number: number;
  readonly version: number;
  readonly isCancelled: boolean;
  readonly parcelIds: readonly string[];
}

export type TripNews =
  | { readonly kind: "ADDED"; readonly trip: SeenTrip }
  | {
      readonly kind: "CHANGED";
      readonly trip: SeenTrip;
      readonly more: number;
      readonly fewer: number;
    }
  /** `inBag` counts what was loaded already and must not be delivered any more. */
  | { readonly kind: "CANCELLED"; readonly trip: SeenTrip; readonly inBag: number };

export const seenNow = (trips: readonly Trip[]): readonly SeenTrip[] =>
  trips.map(({ id, number, version, isCancelled, stops }) => ({
    id,
    number,
    version,
    isCancelled,
    parcelIds: stops.flatMap(({ parcels }) => parcels.map(({ parcelId }) => parcelId)),
  }));

/**
 * What changed while the phone was offline or in a pocket. A trip that the server no longer sends
 * counts as cancelled, unless nothing of it was left to do. The first list of all is no news.
 */
export function tripNews(
  seen: readonly SeenTrip[] | null,
  trips: readonly Trip[],
  isHeld: (parcelId: string) => boolean,
  isGone: (parcelId: string) => boolean,
): readonly TripNews[] {
  if (seen === null) return [];
  const now = seenNow(trips);
  const cancelled = (trip: SeenTrip): TripNews => ({
    kind: "CANCELLED",
    trip,
    inBag: trip.parcelIds.filter(isHeld).length,
  });
  const lost = seen.filter(
    ({ id, isCancelled, parcelIds }) =>
      !isCancelled && !now.some((one) => one.id === id) && !parcelIds.every(isGone),
  );
  const changed = now.flatMap((trip): readonly TripNews[] => {
    const before = seen.find(({ id }) => id === trip.id);
    if (before === undefined) return trip.isCancelled ? [] : [{ kind: "ADDED", trip }];
    if (trip.isCancelled) {
      if (before.isCancelled) return [];
      const parcelIds = [...new Set([...before.parcelIds, ...trip.parcelIds])];
      return [cancelled({ ...trip, parcelIds })];
    }
    if (trip.version <= before.version) return [];
    const countNotIn = (these: readonly string[], those: readonly string[]) =>
      these.filter((parcelId) => !those.includes(parcelId)).length;
    return [
      {
        kind: "CHANGED",
        trip,
        more: countNotIn(trip.parcelIds, before.parcelIds),
        fewer: countNotIn(before.parcelIds, trip.parcelIds),
      },
    ];
  });
  return [...lost.map(cancelled), ...changed];
}
