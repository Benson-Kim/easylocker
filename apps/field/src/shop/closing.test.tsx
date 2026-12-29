// @vitest-environment happy-dom
import { afterEach, expect, test, vi } from "vitest";

import { cleanup, onScreen } from "../../preview/onScreen";
import { MARY, ROSE, squareOf } from "../../preview/sample/shop";
import { NOW } from "../../preview/sample/work";
import { sampleWorld, type World } from "../../preview/sample/world";
import {
  compare,
  isFullCountDue,
  parcelToLookFor,
  type ShelfToday,
  shelvesToCount,
} from "./closing";
import { shelfChoices } from "./shelves";

vi.mock("@noble/curves/ed25519.js", () => import("../offline/testing/nativeEd25519"));
afterEach(cleanup);

const DAY = 86_400_000;
const shelf = (name: string, more: Partial<ShelfToday> = {}): ShelfToday => ({
  shelf: name,
  parcelIds: [`${name}1`, `${name}2`],
  hasMoved: false,
  isInDoubt: false,
  ...more,
});

test("only shelves with something new or doubtful are counted, unless all are", () => {
  const all = [shelf("A"), shelf("B", { hasMoved: true }), shelf("C", { isInDoubt: true })];
  expect(shelvesToCount(all, false).map((one) => one.shelf)).toEqual(["B", "C"]);
  expect(shelvesToCount(all, true)).toHaveLength(3);
});

test.each([
  ["never counted, first parcel today", null, 0, 0, false],
  ["six days ago", 6, 0, 0, false],
  ["a week ago, quiet", 7, 0, 5, true],
  ["a week ago, busy", 7, 0, 6, false],
  ["ten days ago, busy", 10, 0, 99, true],
  ["never counted, first parcel a week ago", null, 7, 0, true],
])("a full count when %s", (_, counted, first, movementsToday, expected) => {
  const lastFullCountMs = counted === null ? null : NOW - counted * DAY;
  const day = { lastFullCountMs, firstParcelMs: NOW - first * DAY, movementsToday };
  expect(isFullCountDue(day, NOW)).toBe(expected);
});

test("a shop that never held a parcel is asked for nothing", () => {
  const day = { lastFullCountMs: null, firstParcelMs: null, movementsToday: 0 };
  expect(isFullCountDue(day, NOW)).toBe(false);
});

test("the parcel to look at changes with the day, and there is none on empty shelves", () => {
  const shelves = [shelf("A"), shelf("B")];
  const chosen = [0, 1, 2, 3].map((day) => parcelToLookFor(shelves, NOW + day * DAY)?.parcelId);
  expect(new Set(chosen).size).toBe(4);
  expect(parcelToLookFor([shelf("A", { parcelIds: [] })], NOW)).toBeNull();
});

test("counting says less, the same or more", () => {
  expect([1, 2, 3].map((n) => compare(shelf("A"), n))).toEqual(["FEWER", "SAME", "MORE"]);
});

test("the busiest shelves are offered first, and never the two that are apart", () => {
  const on = (shelfName: string) => ({ parcelId: "p", shelf: shelfName, atMs: 0, by: null });
  expect(shelfChoices([on("C"), on("B"), on("B"), on("OUT"), on("EVIDENCE")])).toEqual(["B", "C"]);
  expect(shelfChoices([])).toEqual(["A", "B", "C"]);
});

type App = ReturnType<typeof onScreen>;

/** Peter's and Brian's parcels came today and stand on shelf A. */
async function evening(more: Record<string, string> = {}): Promise<[World, App]> {
  const world = await sampleWorld({ shop: [MARY, ROSE] });
  for (const [parcelId, name] of Object.entries({ "p-peter": "A", "p-brian": "A", ...more })) {
    await world.records.write("app_shelves", parcelId, {
      parcelId,
      shelf: name,
      atMs: NOW,
      by: MARY.name,
    });
  }
  return [world, onScreen(world)];
}

test("a day that agrees is closed with one number for each shelf that changed", async () => {
  const [, app] = await evening();
  await app.press("End the day");
  await app.see("Look at 1 shelf");
  await app.press("Start to count");
  expect(app.text()).not.toMatch(/list says|2 of|should be/i);
  await app.type("2");
  await app.press("Next");
  await app.press("Yes, it is there");
  await app.see("The day is closed");
  await app.press("Done");
  await app.see("Who is on duty?");
  expect(app.effort).toEqual({ presses: 5, digits: 1, scans: 0 });
});

test("one fewer: counted again, then named, then looked for", async () => {
  const [world, app] = await evening();
  await app.press("End the day");
  await app.press("Start to count");
  await app.type("1");
  await app.press("Next");
  await app.see("Count once more");
  await app.type("1");
  await app.press("Next");
  await app.see("Which of these do you see?");
  await app.check("31074");
  await app.press("1 is not there");
  await app.press("Yes, it is there");
  await app.see("The day is closed");
  await app.see("Not found");
  const kept = await world.records.read<{ list: { parcelId: string }[] }>(
    "app_state",
    "shop_not_found",
  );
  expect(kept?.list.map(({ parcelId }) => parcelId)).toEqual(["p-brian"]);
});

test("one more: a scan puts a parcel from another shelf right, and a stranger is kept apart", async () => {
  const [, app] = await evening({ "p-brian": "B" });
  await app.press("End the day");
  await app.press("Start to count");
  await app.type("2");
  await app.press("Next");
  await app.see("Count once more");
  await app.type("2");
  await app.press("Next");
  await app.show("4821664055237");
  await app.see("55237 is on this shelf now");
  await app.show("4819883402760");
  await app.see("02760 is on no list of this phone");
  await app.press("Next");
  await app.see("2 of 2");
});

test("the number is right and one parcel is not: the one that is looked at finds it", async () => {
  const [, app] = await evening();
  await app.press("End the day");
  await app.press("Start to count");
  await app.type("2");
  await app.press("Next");
  await app.press("No, it is not");
  await app.see("The day is closed");
  await app.see("Not found");
});

test("closed in the middle of counting, nothing is on record as counted", async () => {
  const [world, app] = await evening();
  await app.press("End the day");
  await app.press("Start to count");
  await app.type("2");
  const again = onScreen(world, world.restarted());
  await again.see("Here now");
  expect(again.text()).not.toContain("The day was closed");
});

test("a parcel that nobody has put anywhere yet is asked about as well", async () => {
  const world = await sampleWorld({ shop: [MARY], holds: [], arms: [] });
  const app = onScreen(world);
  await app.see("Here now");
  await app.press("Scan");
  await app.show(squareOf());
  await app.show("4821709364412");
  await app.press("I have this parcel");
  await app.press("Later");
  await app.press("End the day");
  await app.press("Start to count");
  await app.see("Not on a shelf yet");
});
