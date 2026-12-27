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
