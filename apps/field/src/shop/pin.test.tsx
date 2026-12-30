// @vitest-environment happy-dom
import { afterEach, expect, test, vi } from "vitest";

import { cleanup, onScreen } from "../../preview/onScreen";
import { MARY, ROSE } from "../../preview/sample/shop";
import { sampleWorld, type World } from "../../preview/sample/world";
import { Pins } from "./pins";

vi.mock("@noble/curves/ed25519.js", () => import("../offline/testing/nativeEd25519"));
afterEach(cleanup);

const mary = new RegExp(`^${MARY.name}`);
const rose = new RegExp(`^${ROSE.name}`);
const MARYS = "7391";
const ROSES = "8052";
const READS = { accepts: ["ON_DUTY"] };

const pinsOf = ({ device }: World) => new Pins(device.keys, device.random, device.clock);

/** Mary serves, and it is Rose's turn. */
async function twoPeople(pins: Partial<Record<"mary" | "rose", string>> = {}, more: object = {}) {
  const world = await sampleWorld({ shop: [MARY, ROSE], ...READS, ...more });
  if (pins.mary) await pinsOf(world).set(MARY.id, pins.mary);
  if (pins.rose) await pinsOf(world).set(ROSE.id, pins.rose);
  const app = onScreen(world);
  await app.press(new RegExp(`${MARY.name} on duty`));
  return { world, app };
}

const duties = async ({ device }: World) =>
  (await device.provenEvents())
    .filter(({ kind }) => kind === "ON_DUTY")
    .map(({ payload }) => [payload["person_id"], payload["checked_by"]]);

test("the right number puts its person on duty, and the record says that it was checked", async () => {
  const { world, app } = await twoPeople({ rose: ROSES });
  await app.press(rose);
  await app.see(`${ROSE.name}, type your 4 digits`);
  await app.type(ROSES);
  await app.press("Check");
  await app.see(`${ROSE.name} on duty`);
  expect((await duties(world)).at(-1)).toEqual([ROSE.id, "PIN"]);
  const kept = JSON.stringify([...world.device.keys.values, await world.device.provenEvents()]);
  expect(kept).not.toContain(ROSES);
});

test("a wrong number says how many tries are left, and then waits, but nobody is stopped", async () => {
  const { world, app } = await twoPeople({ rose: ROSES });
  await app.press(rose);
  for (const left of [4, 3, 2, 1]) {
    await app.type("1112");
    await app.press("Check");
    await app.see(`${left} more tries before a wait`);
  }
  await app.type("1112");
  await app.press("Check");
  await app.see("Too many tries");
  await app.press("Go on without it");
  await app.see(`${ROSE.name} on duty`);
  expect((await duties(world)).at(-1)).toEqual([ROSE.id, null]);
});

test("the wait is still there after the app was closed", async () => {
  const { world, app } = await twoPeople({ rose: ROSES });
  await app.press(rose);
  for (const said of [/4 more/, /3 more/, /2 more/, /1 more/, /Too many tries/]) {
    await app.type("1112");
    await app.press("Check");
    await app.see(said);
  }
  cleanup();
  const again = onScreen(world, world.restarted());
  await again.press(new RegExp(`${MARY.name} on duty`));
  await again.press(rose);
  await again.see("Too many tries");
});

test("one person alone is never asked for a number", async () => {
  const world = await sampleWorld({ shop: [MARY], ...READS });
  await pinsOf(world).set(MARY.id, MARYS);
  const app = onScreen(world);
  await app.press(new RegExp(`${MARY.name} on duty`));
  await app.press(mary);
  await app.settle();
  expect(app.text()).not.toMatch(/4 digits|number here yet/);
});

test("whoever has no number is offered one once a day, and goes on with one press", async () => {
  const { world, app } = await twoPeople();
  await app.press(rose);
  await app.see(`${ROSE.name} has no number here yet`);
  await app.press("Go on without it");
  await app.press(new RegExp(`${ROSE.name} on duty`));
  await app.press(mary);
  await app.press("Go on without it");
  await app.press(new RegExp(`${MARY.name} on duty`));
  await app.press(rose);
  await app.see(`${ROSE.name} on duty`);
  expect(await duties(world)).toContainEqual([ROSE.id, null]);
});

test("without network nobody is told to make a number that they cannot make", async () => {
  const { world, app } = await twoPeople();
  world.phone.setOnline(false);
  await app.press(rose);
  await app.see(`${ROSE.name} on duty`);
});

test("a forgotten number is cleared by whoever set up the phone, without network", async () => {
  const { world, app } = await twoPeople({ mary: MARYS, rose: ROSES });
  await world.records.write("app_state", "keeper", { id: MARY.id });
  world.phone.setOnline(false);
  await app.press(rose);
  await app.press("I forgot it");
  await app.press(/clears it/);
  await app.see(`${MARY.name}, type your 4 digits`);
  await app.type(MARYS);
  await app.press("Check");
  await app.see("choose 4 digits that only you know");
  await app.see("Not your M-PESA PIN");
  await app.type("4321");
  await app.press("Next");
  await app.see("Too easy to guess");
  await app.type("6284");
  await app.press("Next");
  await app.type("6285");
  await app.press("Keep this number");
  await app.see("They were not the same");
  await app.type("6284");
  await app.press("Next");
  await app.type("6284");
  await app.press("Keep this number");
  await app.see(`${ROSE.name} on duty`);
  expect((await duties(world)).at(-1)).toEqual([ROSE.id, "PIN"]);
  expect(await pinsOf(world).check(ROSE.id, "6284")).toEqual({ state: "RIGHT" });
});

test("nobody clears a number with their own, unless they set up the phone", async () => {
  const { world, app } = await twoPeople({ mary: MARYS, rose: ROSES });
  await world.records.write("app_state", "keeper", { id: ROSE.id });
  await app.press(rose);
  await app.press("I forgot it");
  await app.see("Get a code by SMS and make a new one");
  expect(app.text()).not.toContain("clears it");
});

test("a server that does not read it gets no such record, and the work goes on", async () => {
  const world = await sampleWorld({ shop: [MARY, ROSE] });
  await pinsOf(world).set(ROSE.id, ROSES);
  const app = onScreen(world);
  await app.press(new RegExp(`${MARY.name} on duty`));
  await app.press(rose);
  await app.type(ROSES);
  await app.press("Check");
  await app.see(`${ROSE.name} on duty`);
  expect(await duties(world)).toEqual([]);
});

test("who served is written in front of what they record, also when the server says late that it reads it", async () => {
  const world = await sampleWorld({ shop: [MARY, ROSE] });
  const app = onScreen(world);
  await app.settle();
  world.sync.accepts = ["ON_DUTY"];
  for (const number of ["4820552831074", "4821664055237"]) {
    await app.press("Scan");
    await app.show(number);
    await app.press("Hand it to the customer");
    await app.press("Not what they ordered");
    await app.choose("It is not what I ordered");
    await app.press("Next");
    await app.see("It goes back to the seller");
    await app.settle();
    await app.pressTab("Today").catch(() => app.press("Next customer"));
  }
  const made = (await world.device.provenEvents()).slice(-3);
  expect(made.map(({ kind }) => kind)).toEqual(["ATTEMPT_FAILED", "ON_DUTY", "ATTEMPT_FAILED"]);
  expect(made[1]?.payload).toEqual({ person_id: MARY.id, checked_by: null });
});
