// @vitest-environment happy-dom
import { afterEach, expect, test, vi } from "vitest";

import { cleanup, onScreen } from "../../preview/onScreen";
import { CODE, DIGITS, sampleWorld } from "../../preview/sample/world";

vi.mock("@noble/curves/ed25519.js", () => import("../offline/testing/nativeEd25519"));
afterEach(cleanup);

type App = ReturnType<typeof onScreen>;

/**
 * What each main task may cost, counted from Today to the next task. SCREENS.md has the same table
 * with the numbers from before. A change that needs more has to be a decision, so it fails here.
 */
const MOST = {
  collect: { presses: 5, digits: 6, scans: 1 },
  deliver: { presses: 9, digits: 10, scans: 1 },
  deliverScanned: { presses: 8, digits: 10, scans: 1 },
  deliverPaid: { presses: 12, digits: 10, scans: 1 },
  nobody: { presses: 7, digits: 0, scans: 0 },
  endOfDay: { presses: 5, digits: 0, scans: 0 },
} as const;

async function typeProof(app: App) {
  await app.type(DIGITS);
  await app.press("Next");
  await app.type(CODE);
  await app.press("Check");
}

async function giveTo(app: App, name: string) {
  await app.press(`${name} has it`);
  await app.see("Handed over");
  await app.press("Next job");
  await app.see("with you");
}

test("collect a parcel whose booking the phone knows", async () => {
  const app = onScreen(await sampleWorld());
  await app.press("Scan a parcel");
  await app.show("4821709364412");
  await app.choose("A shoe box");
  await app.press("Yes: the seller’s code");
  await app.type(CODE);
  await app.press("Check");
  await app.press("Done here");
  expect(app.effort).toEqual(MOST.collect);
});

test("deliver a parcel with nothing to pay, from the list", async () => {
  const app = onScreen(await sampleWorld());
  await app.pressTab("Holding");
  await app.press(/4820 5528 31074/);
  await app.press("I am at the door");
  await app.press("Scan the parcel");
  await app.show("4820552831074");
  await app.press("Peter types the digits");
  await typeProof(app);
  await giveTo(app, "Peter");
  expect(app.effort).toEqual(MOST.deliver);
});

test("deliver a parcel that was scanned at the door, which counts as the scan before the code", async () => {
  const app = onScreen(await sampleWorld());
  await app.press("Scan a parcel");
  await app.show("4820552831074");
  await app.press("I am at the door");
  await app.press("Peter is here");
  await app.press("Peter types the digits");
  await typeProof(app);
  await giveTo(app, "Peter");
  expect(app.effort).toEqual(MOST.deliverScanned);
});

test("deliver a parcel whose buyer pays the seller", async () => {
  const world = await sampleWorld();
  const app = onScreen(world);
  await app.pressTab("Holding");
  await app.press(/4821 6640 55237/);
  await app.press("I am at the door");
  await app.press("Scan the parcel");
  await app.show("4821664055237");
  await app.press("Next: they pay the seller");
  await app.press("The buyer says they have paid");
  await world.arm("HANDOVER", "p-brian");
  await app.press("Look for the answer again");
  await app.press(/Next/);
  await typeProof(app);
  await giveTo(app, "Brian");
  expect(app.effort).toEqual(MOST.deliverPaid);
});

test("nobody answers", async () => {
  const world = await sampleWorld();
  const app = onScreen(world);
  await app.pressTab("Holding");
  await app.press(/4820 5528 31074/);
  await app.press("I am at the door");
  await app.press("Nobody here");
  await app.see("of 8 minutes");
  world.phone.elapsed = 9 * 60_000;
  await app.press("Record: nobody answered");
  await app.press("Save it");
  await app.press("Next job");
  await app.see("with you");
  expect(app.effort).toEqual(MOST.nobody);
});

test("end the day with nothing left", async () => {
  const world = await sampleWorld({ holds: [] });
  const starting = onScreen(world);
  await starting.pressTab("More");
  await starting.press(/^My shift/);
  await starting.press("Start my shift");
  await starting.see("You are on shift");
  const app = onScreen(world, world.restarted());
  await app.pressTab("More");
  await app.press(/^My shift/);
  await app.press("End my shift");
  await app.press("End my shift");
  await app.press("Done");
  expect(app.effort).toEqual(MOST.endOfDay);
});
