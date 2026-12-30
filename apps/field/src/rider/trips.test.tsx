// @vitest-environment happy-dom
import { afterEach, expect, test, vi } from "vitest";

import { cleanup, onScreen, squareOn } from "../../preview/onScreen";
import { SHOP, squareOf } from "../../preview/sample/shop";
import { brian, NOW, peter, sampleServer, trips } from "../../preview/sample/work";
import { CODE, DIGITS, sampleWorld } from "../../preview/sample/world";
import { type Answer, answered, NOT_AVAILABLE } from "../work/answer";
import type { Trip } from "../work/ports";
import { readTicket, writeTicket } from "../work/ticket";

vi.mock("@noble/curves/ed25519.js", () => import("../offline/testing/nativeEd25519"));
afterEach(cleanup);

type App = ReturnType<typeof onScreen>;
const HUB = { kind: "LOCATION", id: SHOP.id, name: "Thika hub" } as const;
const TRIP_2 = ["4821709364412", "4820331649520", "4819883402760"];
const [first, second] = trips as [Trip, Trip];

/** The planner's side: what it sends can change, and the phone hears of it when it asks. */
async function planned(
  start: readonly Trip[] = trips,
  giveBack: () => Answer<true> = () => answered(true, NOW),
) {
  const plan = { trips: start, isReachable: true, given: [] as string[] };
  const server = sampleServer(() => NOW);
  const world = await sampleWorld({
    server: {
      ...server,
      jobs: {
        ...server.jobs,
        work: async () =>
          world.phone.isOnline()
            ? answered({ jobs: [brian, peter], offers: [], blocked: null, trips: plan.trips }, NOW)
            : { state: "NO_NETWORK" as const },
        giveTripBack: async (id: string) => {
          plan.given.push(id);
          return giveBack();
        },
      },
    },
  });
  return { world, plan };
}

async function deliverPeters(app: App) {
  await app.pressTab("Holding");
  await app.press(/4820 5528 31074/);
  await app.press("I am at the door");
  await app.press("Scan the parcel");
  await app.show("4820552831074");
  await app.press("Peter types the digits");
  await app.type(DIGITS);
  await app.press("Next");
  await app.type(CODE);
  await app.press("Check");
  await app.press("Peter has it");
  await app.press("Next job");
}

async function briansIsClosed(app: App) {
  await app.pressTab("Holding");
  await app.press(/4821 6640 55237/);
  await app.press("Could not deliver");
  await app.press(/^The place is closed/);
  await app.press("Save it");
  await app.press("Next job");
}

const load = async (app: App, labels: readonly string[]) => {
  await app.press(/^Load trip 2/);
  await app.show(squareOf({ from: HUB }));
  await app.see("From Thika hub");
  for (const label of labels) await app.show(label);
  await app.press(/^I have (these|this)/);
};

test("the trip that is ridden and the next one are both on Today, long before the first ends", async () => {
  const { world } = await planned();
  const app = onScreen(world);
  await app.see("Now: trip 1 of 2");
  await app.see("2 stops left");
  await app.see("Next: trip 2");
  await app.see("3 parcels, 2 stops. From Thika hub, by 16:30");
  await app.press(/^Next: trip 2/);
  await app.see("It just fits. Large ones first");
  await app.see("1. Halima Yusuf, Makongeni");
  await app.see("Trip 1 still has 2 stops open");
});

test("a stop that is closed on arrival is on record, stays in the bag, and the trip goes on", async () => {
  const { world } = await planned();
  const app = onScreen(world);
  await briansIsClosed(app);
  await app.see("1 stop left");
  await app.press(/^Now: trip 1 of 2/);
  await app.see("Closed at 14:12");
  const events = await world.device.provenEvents();
  expect(events.at(-1)).toMatchObject({ kind: "ATTEMPT_FAILED", payload: { reason: "CLOSED" } });
});

test("back at the hub: what is left over goes in, the next load comes out, and the trip begins", async () => {
  const { world } = await planned();
  const app = onScreen(world);
  await briansIsClosed(app);
  await deliverPeters(app);
  await app.press(/^I am at the hub: next load/);
  await app.see("First: 1 parcel is still in your bag");
  await app.press("Hand them in here");
  await app.press("Show the square for 1 parcel");
  const shown = readTicket(squareOn("They scan this square"));
  if (shown === null) throw new Error("no square on the screen");
  await app.press("Scan their square");
  await app.show(writeTicket({ ...shown, step: "TAKEN", from: HUB }));
  await app.see("Thika hub has them");
  await app.press("Done");
  await app.press(/^I am at the hub: next load/);
  await load(app, TRIP_2);
  await app.see("Trip 2 is loaded");
  await app.press("Start trip 2");
  await app.see("Now: trip 2 of 2");
  expect(app.text()).not.toContain("next load");
});

test("the next load costs three presses from the page of the hub, and one scan for each parcel and the square", async () => {
  const { world } = await planned([{ ...first, stops: [] }, second]);
  const app = onScreen(world);
  await app.press(/^I am at the hub: next load/);
  await app.press("They ride along");
  const before = { ...app.effort };
  await load(app, TRIP_2);
  await app.press("Start trip 2");
  expect(app.effort.presses - before.presses).toBe(3);
  expect(app.effort).toEqual({ presses: 5, digits: 0, scans: 4 });
});

test("a parcel from the first trip rides along, and is asked about again after the second", async () => {
  const { world } = await planned();
  const app = onScreen(world);
  await briansIsClosed(app);
  await deliverPeters(app);
  await app.press(/^I am at the hub: next load/);
  await app.press("They ride along");
  await load(app, TRIP_2);
  await app.press("Start trip 2");
  await app.see("Now: trip 2 of 2");
  await app.pressTab("Holding");
  await app.see("4 parcels with you");
});

test("what is not scanned stays at the hub, is named, and can still be taken with the next square", async () => {
  const { world } = await planned([{ ...first, stops: [] }, second]);
  const app = onScreen(world);
  await app.press(/^I am at the hub: next load/);
  await app.press("They ride along");
  await load(app, TRIP_2.slice(0, 1));
  await app.see("2 of trip 2 stay at the hub");
  await app.see("not on your record: 49520, 02760");
  await app.press("Scan the hub’s next square");
  await app.show(squareOf({ from: HUB, handoverId: "22222222-2222-4222-8222-222222222222" }));
  for (const label of TRIP_2.slice(1)) await app.show(label);
  await app.press("I have these 2 parcels");
  await app.see("Trip 2 is loaded");
});

test("a trip that comes while the phone is offline shows as new, also after a restart, until it is read", async () => {
  const { world, plan } = await planned([first]);
  const app = onScreen(world);
  await app.see("Now: trip 1 of 1");
  world.phone.setOnline(false);
  plan.trips = trips;
  await app.settle();
  expect(app.text()).not.toContain("Trip 2");
  world.phone.setOnline(true);
  await app.see("Trip 2 is new: 3 parcels");
  await app.settle();
  const again = onScreen(world, world.restarted());
  await again.see("Trip 2 is new: 3 parcels");
  await again.press("I have seen it");
  await again.see("Next: trip 2");
  expect(again.text()).not.toContain("is new");
});

test("without network the day is still there, with the time it is from", async () => {
  const { world } = await planned();
  const before = onScreen(world);
  await before.see("Next: trip 2");
  await before.settle();
  world.phone.setOnline(false);
  const app = onScreen(world, world.restarted());
  await app.see("Now: trip 1 of 2");
  await app.see("Next: trip 2");
  await app.see("As of 14:12");
});

test("a trip that was changed while the phone was offline says what is different", async () => {
  const { world, plan } = await planned();
  const app = onScreen(world);
  await app.see("Next: trip 2");
  await app.settle();
  world.phone.setOnline(false);
  plan.trips = [first, { ...second, version: 2, stops: second.stops.slice(0, 1) }];
  world.phone.setOnline(true);
  await app.see("Trip 2 has changed");
  await app.see("2 fewer");
});

test("a trip that is cancelled while the phone was offline is not loaded, and what is loaded goes back", async () => {
  const { world, plan } = await planned();
  const app = onScreen(world);
  await app.see("Now: trip 1 of 2");
  await app.settle();
  world.phone.setOnline(false);
  plan.trips = [
    { ...first, version: 2, isCancelled: true },
    { ...second, version: 2, isCancelled: true },
  ];
  world.phone.setOnline(true);
  await app.see("Trip 1 was cancelled");
  await app.see("2 parcels of it are in your bag. Do not deliver them.");
  await app.see("Trip 2 was cancelled");
  await app.see("Nothing of it is with you");
  await app.press(/^Back at the hub/);
  await app.see("First: 2 parcels are still in your bag");
});

const stopEarly = async (app: App) => {
  await app.pressTab("More");
  await app.press(/^My shift/);
  await app.press("Start my shift");
  await app.press("End my shift");
};

test("a rider who stops early gives the trip back that was not started", async () => {
  const { world, plan } = await planned();
  const app = onScreen(world);
  await stopEarly(app);
  await app.see("1 trip is not started");
  await app.press("Give the trip back");
  await app.see("Given back. Someone else will ride it");
  expect(plan.given).toEqual(["trip-2"]);
});

test("where a trip cannot be given back, nobody is said to have been told", async () => {
  const { world } = await planned(trips, () => NOT_AVAILABLE);
  const app = onScreen(world);
  await stopEarly(app);
  await app.press("Give the trip back");
  await app.see("Nobody has been told");
  expect(app.text()).not.toContain("Given back");
});
