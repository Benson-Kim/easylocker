// @vitest-environment happy-dom
import { afterEach, expect, test, vi } from "vitest";

import { cleanup, onScreen } from "../preview/onScreen";
import { CODE, DIGITS } from "../preview/sample/grants";
import { sampleWorld } from "../preview/sample/world";
import { MemoryTextFile } from "../src/offline/testing/fakes";
import { TestPhone } from "../src/offline/testing/phone";
import { Mark } from "./Mark";
import { demoPhone } from "./phone";
import { DemoServer, SELLER_ANSWERS_AFTER_MS, SIGN_IN_CODE } from "./server";
import { startAgain } from "./startAgain";
import { LABELS } from "./world";

vi.mock("@noble/curves/ed25519.js", () => import("../src/offline/testing/nativeEd25519"));
afterEach(cleanup);

/** A day that is not the one of the sample work. */
const SPRING = Date.UTC(2027, 3, 14, 6, 30);

async function newPhone() {
  const world = await sampleWorld();
  const device = new TestPhone();
  device.clock.now = SPRING;
  const file = new MemoryTextFile();
  const { phone, show } = demoPhone(world.phone);
  const run = () => {
    const server = new DemoServer(device.clock, file);
    const { transport, ...rest } = world.environment;
    void transport;
    const onStartAgain = async () => {
      await startAgain(device.parts, device.clock);
      await server.startAgain();
    };
    return onScreen(world, {
      ...rest,
      phone,
      keys: device.keys,
      signingKeys: device.signingKeys,
      marker: device.marker,
      openStore: async () => ({ state: "OPEN", store: device.store }),
      clock: device.clock,
      random: device.random,
      fetch: server.fetch,
      server: server.work,
      mark: <Mark onShow={show} onStartAgain={onStartAgain} />,
    });
  };
  return { device, run };
}

async function started(run: () => ReturnType<typeof onScreen>) {
  const app = run();
  await app.see("DEMO. Sample data");
  await app.write("Your phone number", "0700 000 471");
  await app.press("Send me a code");
  await app.see("If the number ending 471");
  await app.type(SIGN_IN_CODE);
  await app.press("Check");
  await app.press("Use this phone");
  await app.press("Next");
  await app.press("I have read this");
  await app.see("You are holding nothing");
  return app;
}

const [peter, brian] = LABELS;

async function showLabel(app: ReturnType<typeof onScreen>, index: number) {
  await app.press(/Show the sample codes/);
  const buttons = [...document.querySelectorAll("[role=button]")].filter(
    ({ textContent }) => textContent === "Show this label to the scanner",
  );
  await app.click(buttons[index] as HTMLElement);
}

async function collect(app: ReturnType<typeof onScreen>, index: number) {
  await app.press("Scan a parcel");
  await showLabel(app, index);
  await app.choose("A shoe box");
  await app.press("Yes: the seller’s code");
  await app.type(CODE);
  await app.press("Check");
  await app.see("From now on you answer for this parcel.");
  await app.press("Done here");
}

async function atTheDoor(app: ReturnType<typeof onScreen>, ending: RegExp) {
  await app.pressTab("Holding");
  await app.press(ending);
  await app.press("I am at the door");
}

async function handOver(app: ReturnType<typeof onScreen>, index: number, name: string) {
  await app.press("Scan the parcel");
  await showLabel(app, index);
  await app.press(`${name} types the digits`);
  await app.type(DIGITS);
  await app.press("Next");
  await app.type(CODE);
  await app.press("Check");
  await app.press(`${name} has it`);
  await app.see("Handed over");
}

test("the demo goes from a new phone to a delivered parcel, and says on each page what it is", async () => {
  const { run, device } = await newPhone();
  const app = await started(run);
  await collect(app, 0);
  await atTheDoor(app, /4820 5528 31074/);
  await handOver(app, 0, "Peter");
  expect(app.text()).toContain("DEMO. Sample data");
  await app.press("Next job");
  await app.see("You are holding nothing");
  expect((await device.provenEvents()).map(({ kind }) => kind)).toEqual(["COLLECT", "HANDOVER"]);
});

test("the seller of the demo answers a little later, also when the app was closed meanwhile", async () => {
  const { run, device } = await newPhone();
  const app = await started(run);
  await collect(app, 1);
  await atTheDoor(app, /4821 6640 55237/);
  await app.press("Scan the parcel");
  await showLabel(app, 1);
  await app.press("Next: they pay the seller");
  await app.press("The buyer says they have paid");
  await app.press("Look for the answer again");
  await app.see("The seller has not confirmed yet");
  await app.settle();
  device.clock.now += SELLER_ANSWERS_AFTER_MS;
  const again = run();
  await again.press(/You are at a stop/);
  await handOver(again, 1, "Brian");
});

test("the demo is a shop for whoever signs in with one of its numbers", async () => {
  const { run, device } = await newPhone();
  const app = run();
  await app.write("Your phone number", "0700 000 118");
  await app.press("Send me a code");
  await app.see("If the number ending 118");
  await app.type(SIGN_IN_CODE);
  await app.press("Check");
  await app.press("Yes, this is our shop");
  await app.press("Use this phone");
  await app.press("Next");
  await app.press("I have read this");
  await app.press("Someone else");
  await app.write("Your phone number", "0700 000 402");
  await app.press("Send me a code");
  await app.see("If the number ending 402");
  await app.type(SIGN_IN_CODE);
  await app.press("Check");
  await app.press("Not now");
  await app.see("Rose Akinyi on duty");
  await app.press("Scan");
  await app.press(/Show the sample codes/);
  await app.press("Show this square to the scanner");
  await app.see("From Kevin Otieno");
  await showLabel(app, 0);
  await app.press("I have this parcel");
  await app.press("A");
  await app.press("It is on the shelf");
  await app.press("A customer is here");
  await app.type("31074");
  await app.press("Hand it to the customer");
  await handOver(app, 0, "Peter");
  expect((await device.provenEvents()).map(({ kind }) => kind)).toEqual(["TRANSFER", "HANDOVER"]);
});

test("starting again leaves nothing of the round before", async () => {
  const { run, device } = await newPhone();
  const app = await started(run);
  await collect(app, 0);
  await app.press(/Show the sample codes/);
  await app.press("Start the demo again");
  await app.settle();
  expect(device.disk.records.size).toBe(0);
  expect(device.marker.text).toBeNull();
  await started(run);
});

test("the sample labels belong to the sample people", () => {
  expect([peter?.person, brian?.person]).toEqual(["Peter Kiprono", "Brian Mutua"]);
});
