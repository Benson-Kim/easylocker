// @vitest-environment happy-dom
import { afterEach, expect, test, vi } from "vitest";

import { cleanup, onScreen } from "../../preview/onScreen";
import { MARY } from "../../preview/sample/shop";
import { CODE, DIGITS, sampleWorld, type World } from "../../preview/sample/world";

vi.mock("@noble/curves/ed25519.js", () => import("../offline/testing/nativeEd25519"));
afterEach(cleanup);

const PETER = ["p-peter", "4820552831074"] as const;
const SHOWN = /4820 5528 31074/;
const STAYS = "This parcel stays with you";

const stop = async (world: World, app: ReturnType<typeof onScreen>) => {
  world.stays.push(PETER);
  world.phone.comeToFront();
  await app.settle();
};
const kinds = async ({ device }: World) => (await device.provenEvents()).map(({ kind }) => kind);

test("a rider reads that a stopped parcel stays, whom to call, and what to say to the police", async () => {
  const world = await sampleWorld();
  world.stays.push(PETER);
  const app = onScreen(world);
  await app.press(new RegExp(`^${STAYS}`));
  await app.see("Do not give it to anybody");
  await app.see("Call support");
  expect(app.text()).not.toContain("I am at the door");
  await app.press("Somebody says they are police and wants a parcel");
  await app.see("Give nothing before you have called us");
  await app.see("Do not use a number that they give you");
  await app.see("Your safety comes first");
});

test("it comes up in the middle of a hand-over, before the code, and nothing is recorded", async () => {
  const world = await sampleWorld();
  const app = onScreen(world);
  await app.pressTab("Holding");
  await app.press(SHOWN);
  await app.press("I am at the door");
  await app.see("Peter");
  await stop(world, app);
  await app.see(STAYS);
  await app.press("Back");
  await app.pressTab("Today");
  expect(app.text()).not.toContain("You are at a stop");
  expect(await kinds(world)).not.toContain("HANDOVER");
});

test("it may go on as soon as the server no longer names it, and not before, also after a restart", async () => {
  const world = await sampleWorld();
  const app = onScreen(world);
  await stop(world, app);
  cleanup();
  world.phone.setOnline(false);
  const again = onScreen(world, world.restarted());
  await again.pressTab("Holding");
  await again.see("Must stay with you");
  await again.press(SHOWN);
  await again.see(STAYS);
  world.stays.length = 0;
  world.phone.setOnline(true);
  await again.see("I am at the door");
});

test("a stopped parcel is left out of what a rider hands in, and is said to stay", async () => {
  const world = await sampleWorld();
  const app = onScreen(world);
  await stop(world, app);
  await app.pressTab("Holding");
  await app.press(/shop or hub|Hand in/i);
  await app.see(/Not on this list: .*Our office stopped it/);
  expect(app.text()).not.toMatch(SHOWN);
  expect(app.text()).toContain("4821 6640 55237");
});

test("a shop does not hand a stopped parcel out, also when its buyer is there with the code", async () => {
  const world = await sampleWorld({ shop: [MARY] });
  const app = onScreen(world);
  await stop(world, app);
  await app.press("Scan");
  await app.show(PETER[1]);
  await app.see(STAYS);
  expect(app.text()).not.toContain("Hand it to the customer");
});

test("once the code was right it is on record with the buyer, so it is finished", async () => {
  const world = await sampleWorld({ shop: [MARY] });
  const app = onScreen(world);
  await app.press("Scan");
  await app.show(PETER[1]);
  await app.press("Hand it to the customer");
  await app.press("Peter types the digits");
  await app.type(DIGITS);
  await app.press("Next");
  await app.see("The code from the SMS");
  await app.type(CODE);
  await app.press("Check");
  await app.see("Peter has it");
  await stop(world, app);
  await app.press("Peter has it");
  await app.see("Handed over");
});

test("a phone without network records a hand-over of a parcel that it does not know is stopped", async () => {
  const world = await sampleWorld({ shop: [MARY] });
  world.phone.setOnline(false);
  world.stays.push(PETER);
  const app = onScreen(world);
  await app.press("Scan");
  await app.show(PETER[1]);
  await app.see("Hand it to the customer");
});
