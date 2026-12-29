import { expect, test } from "vitest";

import { MemoryDisk, MemoryStore } from "../offline/testing/memoryStore";
import { AppRecords } from "./appRecords";
import { mayRecordNobodyAnswered, metresBetween, Visits, WaitMeter } from "./visits";

const MINUTE = 60_000;
const seen = { arrivedAtMs: 1_000, position: null, distanceM: null };

function visitsOn(disk = new MemoryDisk()) {
  return { disk, visits: new Visits(new AppRecords(new MemoryStore(disk))) };
}

test("the first arrival counts, whatever is pressed later and after a restart", async () => {
  const { disk, visits } = visitsOn();
  await visits.arrive("p", seen, "one");
  await visits.called("p", { atMs: 2_000, result: "DIALLER" });
  const again = await visitsOn(disk).visits.arrive("p", { ...seen, arrivedAtMs: 9_000 }, "two");
  expect(again).toMatchObject({ arrivedAtMs: 1_000, recordKey: "one" });
  expect(again.calls).toHaveLength(1);
});

test("a new visit starts after the rider has left", async () => {
  const { visits } = visitsOn();
  await visits.arrive("p", seen, "one");
  await visits.leave("p", 5_000);
  expect(await visits.open("p")).toBeNull();
  expect(await visits.called("p", { atMs: 6_000, result: "OFF" })).toBeNull();
  const next = await visits.arrive("p", { ...seen, arrivedAtMs: 9_000 }, "two");
  expect(next).toMatchObject({ recordKey: "two", calls: [] });
});

test("saying twice that the buyer paid keeps the first time", async () => {
  const { visits } = visitsOn();
  await visits.arrive("p", seen, "one");
  await visits.claimedPaid("p", 3_000);
  expect(await visits.claimedPaid("p", 8_000)).toMatchObject({ claimedPaidAtMs: 3_000 });
});

test("an arrival that could not be stored is an error and leaves nothing", async () => {
  const { disk, visits } = visitsOn();
  disk.capacity = 10;
  await expect(visits.arrive("p", seen, "one")).rejects.toMatchObject({ code: "STORAGE_FULL" });
  expect(await visits.open("p")).toBeNull();
});

test("the wait goes on by elapsed time when the clock is changed or midnight passes", () => {
  let elapsed = 100;
  const meter = new WaitMeter(1_000, 1_000 + 3 * MINUTE, () => elapsed);
  elapsed += 5 * MINUTE;
  expect(meter.read()).toBe(8 * MINUTE);
  expect(new WaitMeter(9_000_000, 1_000, () => elapsed).read()).toBe(0);
});

test("nobody answered needs the whole wait, and calls only from a rider who has a number to call", () => {
  const calls = [1, 2, 3].map((atMs) => ({ atMs, result: "NO_ANSWER" as const }));
  expect(mayRecordNobodyAnswered(8 * MINUTE, calls, true)).toBe(true);
  expect(mayRecordNobodyAnswered(8 * MINUTE - 1, calls, true)).toBe(false);
  expect(mayRecordNobodyAnswered(9 * MINUTE, calls.slice(1), true)).toBe(false);
  expect(mayRecordNobodyAnswered(8 * MINUTE, [], false)).toBe(true);
  expect(mayRecordNobodyAnswered(8 * MINUTE - 1, [], false)).toBe(false);
});

test("the distance to a pin is right to a few metres", () => {
  const thika = { lat_e7: -10_333_000, lon_e7: 370_693_000, accuracy_m: 5 };
  const metres = metresBetween(thika, { ...thika, lat_e7: thika.lat_e7 + 90_000 });
  expect(metres).toBeGreaterThan(995);
  expect(metres).toBeLessThan(1_006);
});

const GATE = { lat_e7: -12_676_000, lon_e7: 368_108_000, accuracy_m: 12 };
const flat = (person: string, directions: string | null = "Blue gate") => ({
  person,
  name: "Westlands",
  directions,
  pin: null,
});

test("six parcels in one building are one visit, and each neighbour is still waited for", async () => {
  const { visits } = visitsOn();
  const doors: Record<string, ReturnType<typeof flat>> = { a: flat("Asha"), b: flat("Brian") };
  const doorOf = (parcelId: string) => doors[parcelId] ?? null;
  await visits.arrive("a", seen, "one", doorOf);
  await visits.called("a", { atMs: 2_000, result: "DIALLER" });
  await visits.leave("a", 9 * MINUTE);

  const next = await visits.arrive("b", { ...seen, arrivedAtMs: 12 * MINUTE }, "two", doorOf);

  expect(next).toMatchObject({ id: "one", recordKey: "two", arrivedAtMs: 12 * MINUTE, calls: [] });
});

test("nobody waits and calls again for a second parcel of the same person", async () => {
  const { visits } = visitsOn();
  const doorOf = () => flat("Asha");
  await visits.arrive("a", seen, "one", doorOf);
  await visits.called("a", { atMs: 2_000, result: "DIALLER" });
  await visits.leave("a", 9 * MINUTE);

  const next = await visits.arrive("b", { ...seen, arrivedAtMs: 10 * MINUTE }, "two", doorOf);
  expect(next).toMatchObject({ id: "one", arrivedAtMs: 1_000 });
  expect(next.calls).toHaveLength(1);

  await visits.leave("b", 10 * MINUTE);
  const later = await visits.arrive("c", { ...seen, arrivedAtMs: 25 * MINUTE }, "three", doorOf);
  expect(later).toMatchObject({ id: "one", arrivedAtMs: 25 * MINUTE, calls: [] });
});

test.each([
  ["an hour later", { arrivedAtMs: 70 * MINUTE, position: GATE }, flat("Asha")],
  ["at another gate", { arrivedAtMs: 10 * MINUTE, position: null }, flat("Asha", "Red gate")],
  ["in an area without a door", { arrivedAtMs: 10 * MINUTE, position: null }, flat("Asha", null)],
  [
    "with a vague position",
    { arrivedAtMs: 10 * MINUTE, position: { ...GATE, accuracy_m: 400 } },
    flat("Asha", null),
  ],
])("a visit %s is a visit of its own", async (_, when, door) => {
  const { visits } = visitsOn();
  const doorOf = (parcelId: string) => (parcelId === "b" ? door : flat("Asha", null));
  await visits.arrive("a", { ...seen, position: GATE }, "one", doorOf);
  await visits.leave("a", 9 * MINUTE);

  const next = await visits.arrive("b", { ...seen, ...when }, "two", doorOf);

  expect(next.id).toBe("two");
});

test("two positions close together are one visit when no job says where the parcels go", async () => {
  const { visits } = visitsOn();
  await visits.arrive("a", { ...seen, position: GATE }, "one");
  const near = { ...GATE, lat_e7: GATE.lat_e7 + 2_000 };
  const next = await visits.arrive("b", { ...seen, arrivedAtMs: MINUTE, position: near }, "two");
  expect(next.id).toBe("one");
});

test("the phone keeps no position of a visit that is long over", async () => {
  const { disk, visits } = visitsOn();
  await visits.arrive("a", { ...seen, position: GATE }, "one");
  await visits.leave("a", 9 * MINUTE);
  await visits.arrive("b", { ...seen, arrivedAtMs: 10 * MINUTE }, "two");
  const kept = async () => {
    const all = await new AppRecords(new MemoryStore(disk)).within((tx) =>
      tx.list("app_visits", { limit: 10 }),
    );
    return all.filter(({ value }) => value.includes("12676000")).length;
  };
  expect(await kept()).toBe(1);
  await visits.arrive("c", { ...seen, arrivedAtMs: 60 * MINUTE }, "three");
  expect(await kept()).toBe(0);
});
