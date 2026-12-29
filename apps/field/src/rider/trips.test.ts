import { expect, test } from "vitest";

import type { Custody } from "../work/parcelBook";
import type { Trip } from "../work/ports";
import { dayOf, type OnPhone, seenNow, tripNews } from "./trips";

const AT = 1_000;
const trip = (number: number, parcelIds: readonly string[], more: Partial<Trip> = {}): Trip => ({
  id: `trip-${number}`,
  number,
  version: 1,
  from: "Thika hub",
  leaveByMs: null,
  isCancelled: false,
  fit: null,
  stops: parcelIds.map((parcelId) => ({
    jobId: `job-${parcelId}`,
    person: parcelId,
    area: "Thika",
    byMs: null,
    parcels: [{ parcelId, trackingNumber: "4820552831074" }],
    isDone: false,
  })),
  ...more,
});
const custody = (parcelId: string, reason?: string): Custody => ({
  parcelId,
  takenAtMs: 0,
  takenFrom: null,
  release: null,
  takeState: "CONFIRMED",
  takeSequence: 1,
  lastTry: reason === undefined ? null : { atMs: AT, reason },
});
const phone = (more: Partial<OnPhone> = {}): OnPhone => ({
  held: [],
  toGive: [],
  gone: [],
  ...more,
});
const states = (trips: readonly Trip[], on: OnPhone) =>
  dayOf(trips, on).trips.map(({ state }) => state);

const DAY = [trip(2, ["c", "d"]), trip(1, ["a", "b"])];

test("before the first load the first trip is next, in the order of the day", () => {
  const day = dayOf(DAY, phone());
  expect(day.trips.map(({ number }) => number)).toEqual([1, 2]);
  expect([day.current, day.next?.number]).toEqual([null, 1]);
});

test("while the first is ridden the second is next, and nothing is left over", () => {
  const day = dayOf(DAY, phone({ held: [custody("a"), custody("b")] }));
  expect([day.current?.number, day.next?.number, day.leftOver]).toEqual([1, 2, []]);
});

test("a stop that was closed is no longer open, and its parcel is left over once the rest is done", () => {
  const still = dayOf(DAY, phone({ held: [custody("a"), custody("b", "CLOSED")] }));
  expect(still.current?.stops[1]).toMatchObject({ state: "TRIED", tried: { reason: "CLOSED" } });
  expect(still.leftOver).toEqual([]);
  const day = dayOf(DAY, phone({ held: [custody("b", "CLOSED")], gone: [custody("a")] }));
  expect(day.trips.map(({ state }) => state)).toEqual(["BRING_BACK", "TO_LOAD"]);
  expect([day.current, day.next?.number, day.leftOver]).toEqual([null, 2, ["b"]]);
});

test("a parcel from the first trip that rides along does not start the second", () => {
  const riding = phone({ held: [custody("b", "CLOSED"), custody("c")], gone: [custody("a")] });
  const day = dayOf(DAY, riding);
  expect([day.current?.number, day.leftOver]).toEqual([2, ["b"]]);
});

test("a parcel that the buyer gave back is left over, and not a stop to ride to", () => {
  const back: Custody = {
    ...custody("a"),
    takenAtMs: AT,
    takenFrom: { kind: "RECIPIENT", id: "a" },
  };
  const day = dayOf([trip(1, ["a"])], phone({ held: [back] }));
  expect(day.trips[0]?.stops[0]?.tried).toEqual({ atMs: AT, reason: "CAME_BACK" });
  expect([day.current, day.leftOver]).toEqual([null, ["a"]]);
});

test("a trip is under way until the code is right and the parcel is given", () => {
  expect(states([trip(1, ["a"])], phone({ toGive: [custody("a")] }))).toEqual(["UNDER_WAY"]);
  expect(states([trip(1, ["a"])], phone({ gone: [custody("a")] }))).toEqual(["DONE"]);
});

test("what was left at the hub is named, and does not keep the trip open", () => {
  const [only] = dayOf([trip(1, ["a", "b"])], phone({ gone: [custody("a")] })).trips;
  expect([only?.state, only?.toLoad]).toEqual(["DONE", ["b"]]);
});

test("a stop that another phone has finished is done", () => {
  const [stop] = trip(1, ["a"]).stops;
  if (stop === undefined) throw new Error("no stop");
  expect(states([trip(1, [], { stops: [{ ...stop, isDone: true }] })], phone())).toEqual(["DONE"]);
});

test("a cancelled trip is never next, and what is loaded of it is left over", () => {
  const day = dayOf(
    [trip(1, ["a"], { isCancelled: true }), trip(2, ["b"])],
    phone({ held: [custody("a")] }),
  );
  expect([day.next?.number, day.current, day.leftOver]).toEqual([2, null, ["a"]]);
});

test("a trip that lost all its stops asks for no load", () => {
  const day = dayOf([trip(1, []), trip(2, ["b"])], phone());
  expect([day.trips[0]?.state, day.next?.number]).toEqual(["DONE", 2]);
});

const never = () => false;

test("the first list is no news, and neither is the same one again", () => {
  expect(tripNews(null, DAY, never, never)).toEqual([]);
  expect(tripNews(seenNow(DAY), DAY, never, never)).toEqual([]);
});

test("a trip that came while the phone was away is new", () => {
  const news = tripNews(seenNow([trip(1, ["a"])]), [trip(1, ["a"]), trip(2, ["b"])], never, never);
  expect(news).toMatchObject([{ kind: "ADDED", trip: { number: 2 } }]);
});

test("a change says how many parcels came and went, and only a higher version is one", () => {
  const seen = seenNow([trip(1, ["a", "b"])]);
  const changed = trip(1, ["b", "c", "d"], { version: 2 });
  expect(tripNews(seen, [changed], never, never)).toMatchObject([
    { kind: "CHANGED", more: 2, fewer: 1 },
  ]);
  expect(tripNews(seen, [{ ...changed, version: 1 }], never, never)).toEqual([]);
});

test("a cancelled trip says what of it is in the bag, once", () => {
  const seen = seenNow([trip(1, ["a", "b"])]);
  const cancelled = trip(1, [], { version: 2, isCancelled: true });
  const held = (id: string) => id === "a";
  expect(tripNews(seen, [cancelled], held, never)).toMatchObject([{ kind: "CANCELLED", inBag: 1 }]);
  expect(tripNews(seenNow([cancelled]), [cancelled], held, never)).toEqual([]);
});

test("a trip that is no longer sent counts as cancelled, unless it was finished", () => {
  const seen = seenNow([trip(1, ["a"])]);
  expect(tripNews(seen, [], never, never)).toMatchObject([{ kind: "CANCELLED", inBag: 0 }]);
  expect(tripNews(seen, [], never, () => true)).toEqual([]);
});
