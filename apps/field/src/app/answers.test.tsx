// @vitest-environment happy-dom
import { afterEach, expect, test, vi } from "vitest";

import { cleanup, onScreen } from "../../preview/onScreen";
import { MARY, ROSE } from "../../preview/sample/shop";
import { NOW, sampleServer } from "../../preview/sample/work";
import { CODE, DIGITS, sampleWorld, type World } from "../../preview/sample/world";
import { answered } from "../work/answer";
import { worstOf } from "../work/recordState";

vi.mock("@noble/curves/ed25519.js", () => import("../offline/testing/nativeEd25519"));
afterEach(cleanup);

const PETER = "4820552831074";
const LET_OFF = /no longer (with the shop|answer for)/;

async function handOver(world: World) {
  const app = onScreen(world);
  await app.settle();
  await app.press("Scan");
  await app.show(PETER);
  await app.press("Hand it to the customer");
  await app.press("Peter types the digits");
  await app.type(DIGITS);
  await app.press("Next");
  await app.see("The code from the SMS");
  await app.type(CODE);
  await app.press("Check");
  await app.press("Peter has it");
  await app.see("Handed over");
  return app;
}

test.each(["CONFLICT", "QUARANTINED"] as const)(
  "a hand-over that the server answers with %s is not shown as done, and nobody is let off",
  async (outcome) => {
    const world = await sampleWorld({ shop: [MARY, ROSE] });
    world.sync.judge = ({ kind }) => (kind === "HANDOVER" ? outcome : "APPLIED");
    const app = await handOver(world);
    await app.see("Our system did not accept this record");
    expect(app.text()).toContain("Not accepted");
    expect(app.text()).not.toMatch(LET_OFF);
  },
);

test("only a hand-over that the server has settled lets the shop off", async () => {
  const world = await sampleWorld({ shop: [MARY, ROSE] });
  world.sync.judge = () => "APPLIED";
  const app = await handOver(world);
  await app.see(LET_OFF);
  expect(app.text()).toContain("Confirmed");
});

test("a record that has to wait for another one is not settled", async () => {
  const world = await sampleWorld({ shop: [MARY, ROSE] });
  world.sync.judge = ({ kind }) => (kind === "HANDOVER" ? "PENDING" : "APPLIED");
  const app = await handOver(world);
  await app.see("has not settled it yet");
  expect(app.text()).not.toMatch(LET_OFF);
});

test("a visit that the server did not accept is not shown as sent", async () => {
  const world = await sampleWorld({ accepts: ["ATTEMPT_FAILED.visit"] });
  world.sync.judge = ({ kind }) => (kind === "ATTEMPT_FAILED" ? "QUARANTINED" : "APPLIED");
  const app = onScreen(world);
  await app.pressTab("Holding");
  await app.press(/4821 6640 55237/);
  await app.press("I am at the door");
  await app.press("Nobody here");
  world.phone.elapsed += 9 * 60_000;
  await app.press("Record: nobody answered");
  await app.press("Save it");
  await app.see("You still have it");
  await app.see("Our system did not accept this record");
});

test("what is recorded while the phone is still asking the server is sent, not left behind", async () => {
  let goOn: () => void = () => undefined;
  let asked = 0;
  const server = sampleServer(() => NOW);
  const slow = new Promise<void>((resolve) => (goOn = resolve));
  const shift = {
    ...server.shift,
    read: async () => {
      asked += 1;
      if (asked === 1) await slow;
      return answered({ ...(await okOf(server.shift.read())) }, NOW);
    },
  };
  const world = await sampleWorld({ server: { ...server, shift } });
  const app = onScreen(world);
  await vi.waitFor(() => expect(asked).toBe(1));
  const before = world.sync.batches.length;
  await app.pressTab("Holding");
  await app.press(/With you since 11:05/);
  await app.press("I am at the door");
  await app.press("Nobody here");
  await app.press("Not safe: leave now");
  await app.see("It is saved: “not safe”");
  expect(world.sync.batches).toHaveLength(before);
  goOn();
  await vi.waitFor(() => expect(world.sync.batches.length).toBeGreaterThan(before));
  await app.settle();
});

async function okOf<Value>(answer: Promise<{ readonly state: string; readonly value?: Value }>) {
  const { value } = await answer;
  if (value === undefined) throw new Error("the sample server always answers");
  return value;
}

test("a parcel that our office put with somebody else is said on the first page until it is read", async () => {
  const world = await sampleWorld();
  world.sync.settle(1, { with_you: false, corrected_at_ms: NOW });
  const app = onScreen(world);
  await app.see("is on record with someone else now");
  await app.see("If it is still with you, keep it and call support");
  await app.pressTab("Holding");
  expect(app.text()).not.toContain("4821 6640 55237");
  await app.pressTab("Today");
  await app.press("I have read this");
  await app.settle();
  expect(app.text()).not.toContain("someone else now");
  cleanup();
  const again = onScreen(world, world.restarted());
  await again.settle();
  expect(again.text()).not.toContain("someone else now");
});

test("a shop hears of a correction, and not of what its other phone did", async () => {
  const world = await sampleWorld({ shop: [MARY, ROSE] });
  world.sync.settle(1, { with_you: false });
  world.sync.settle(2, { with_you: false, corrected_at_ms: NOW });
  const app = onScreen(world);
  await app.see("is on record with someone else now");
  expect(app.text().match(/is on record with someone else now/g)).toHaveLength(1);
});

test("an answer that got lost is asked about at once, and what was refused is not called done", async () => {
  const world = await sampleWorld({ shop: [MARY, ROSE] });
  world.sync.judge = ({ kind }) => (kind === "HANDOVER" ? "DUPLICATE" : "APPLIED");
  world.sync.settle(3, { outcome: "CONFLICT", reason: "GRANT_REUSED", with_you: true });
  const app = await handOver(world);
  await app.see("Our system did not accept this record");
  expect(app.text()).not.toMatch(LET_OFF);
});

test("of several parcels the worst answer stands for all", () => {
  expect(worstOf(["CONFIRMED", "REFUSED", "WAITING"])).toBe("REFUSED");
  expect(worstOf(["CONFIRMED", "WAITING"])).toBe("WAITING");
  expect(worstOf(["CONFIRMED", "CONFIRMED"])).toBe("CONFIRMED");
  expect(worstOf([])).toBeNull();
});
