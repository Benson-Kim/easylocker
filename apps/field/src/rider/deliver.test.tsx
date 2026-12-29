// @vitest-environment happy-dom
import { afterEach, expect, test, vi } from "vitest";

import { cleanup, onScreen } from "../../preview/onScreen";
import { CODE, DIGITS, sampleWorld, type World } from "../../preview/sample/world";
import { at, brian, NOW, peter, sampleServer } from "../../preview/sample/work";
import { answered } from "../work/answer";

vi.mock("@noble/curves/ed25519.js", () => import("../offline/testing/nativeEd25519"));
afterEach(cleanup);

const PETER = peter.parcels[0]?.trackingNumber ?? "";
const BRIAN = brian.parcels[0]?.trackingNumber ?? "";
const kinds = async ({ device }: World) => (await device.provenEvents()).map(({ kind }) => kind);
const count = async (world: World, kind: string) =>
  (await kinds(world)).filter((one) => one === kind).length;

async function atPetersDoor(world: World) {
  const app = onScreen(world);
  await app.pressTab("Holding");
  await app.press(/4820 5528 31074/);
  await app.press("I am at the door");
  await app.see("Ask for Peter Kiprono");
  return app;
}

async function withParcelInHand(world: World) {
  const app = await atPetersDoor(world);
  await app.press("Scan the parcel");
  await app.show(PETER);
  await app.see("It is the right parcel");
  await app.press("Peter types the digits");
  return app;
}

async function typeProof(app: ReturnType<typeof onScreen>, digits = DIGITS, code = CODE) {
  await app.type(digits);
  await app.press("Next");
  await app.see("The code from the SMS");
  await app.type(code);
  await app.press("Check");
}

test("arrive, scan, digits, code, give: one record, and only then does the parcel leave the list", async () => {
  const world = await sampleWorld();
  const app = await withParcelInHand(world);
  await typeProof(app);
  await app.see("Now give it to Peter");
  expect(app.text()).not.toContain("You no longer answer");
  await app.press("Peter has it");
  await app.see("Handed over");
  await app.press("Next job");
  await app.pressTab("Holding");
  await app.see("1 parcel with you");
  expect(await count(world, "HANDOVER")).toBe(1);
  expect(world.phone.felt.at(-1)).toBe("RIGHT");
});

test("the job leaves the list as soon as the server hears of the code, and the name stays until the parcel is given", async () => {
  let jobs = [peter, brian];
  const server = sampleServer(() => NOW);
  const work = async () => answered({ jobs, offers: [], blocked: null }, NOW);
  const world = await sampleWorld({ server: { ...server, jobs: { ...server.jobs, work } } });
  const app = await withParcelInHand(world);
  jobs = [brian];
  await typeProof(app);
  await app.see("Now give it to Peter");
  await app.settle();
  const again = onScreen(world, world.restarted());
  await again.see("Does Peter have the parcel?");
  await again.press("Yes, Peter has it");
  await again.see("Handed over");
});

test("another customer's parcel is refused before a code can be typed, and nobody is named", async () => {
  const world = await sampleWorld();
  const app = await atPetersDoor(world);
  await app.press("Scan the parcel");
  await app.show(BRIAN);
  await app.see("This is another customer’s parcel");
  expect(app.text()).toContain("55237");
  expect(app.text()).not.toContain("Brian");
  expect(app.text()).not.toContain("digits");
  await app.press("Scan again");
  await app.show(PETER);
  await app.see("It is the right parcel");
  expect(await count(world, "HANDOVER")).toBe(0);
});

test("a wrong code says only that they do not match, counts once, and starts again", async () => {
  const world = await sampleWorld();
  const app = await withParcelInHand(world);
  await typeProof(app, "0000");
  await app.see("These do not match");
  await app.see("4 tries left");
  expect(app.text()).not.toMatch(/wrong (code|digits|number)/i);
  await app.press("Try again");
  await app.see("The last 4 digits of your phone number");
  await typeProof(app);
  await app.see("Now give it to Peter");
  expect(await count(world, "CODE_REJECTED")).toBe(1);
});

test("the fifth wrong code locks it, also after a restart, and the right one does not open it", async () => {
  const world = await sampleWorld();
  const app = await withParcelInHand(world);
  for (let n = 0; n < 5; n += 1) {
    if (n > 0) await app.press("Try again");
    await typeProof(app, DIGITS, "000000");
    await app.see(n < 4 ? "These do not match" : "Locked");
  }
  const again = onScreen(world, world.restarted());
  await again.press(/You are at a stop/);
  await again.press("Scan the parcel");
  await again.show(PETER);
  await again.press("Peter types the digits");
  await again.see("Locked");
  expect(await count(world, "HANDOVER")).toBe(0);
});

test("what was typed is nowhere on the phone, and the screen was guarded meanwhile", async () => {
  const world = await sampleWorld();
  const app = await withParcelInHand(world);
  expect(world.phone.guards.at(-1)).toBe(true);
  await app.type(DIGITS);
  expect(app.text()).not.toContain(DIGITS);
  await app.press("Next");
  await typeProofCode(app);
  await app.see("Now give it to Peter");
  expect(world.phone.guards.at(-1)).toBe(false);
  const kept = [...world.device.disk.records.values(), ...world.device.keys.values.values()].join(
    " ",
  );
  expect(kept).not.toContain(CODE);
  expect(kept).not.toMatch(new RegExp(`"${DIGITS}"`));
});

async function typeProofCode(app: ReturnType<typeof onScreen>) {
  await app.type(CODE);
  expect(app.text()).not.toContain(CODE);
  await app.press("Check");
}

test("the app dies after the right code: the first thing it asks is who has the parcel", async () => {
  const world = await sampleWorld();
  const app = await withParcelInHand(world);
  await typeProof(app);
  await app.see("Now give it to Peter");
  const again = onScreen(world, world.restarted());
  await again.see("Does Peter have the parcel?");
  expect(await again.back()).toBe(true);
  await again.see("Does Peter have the parcel?");
  await again.press("Yes, Peter has it");
  await again.see("Handed over");
  expect(await count(world, "HANDOVER")).toBe(1);
});

test("the code was used and the parcel is still here: it stays on the list, and the app says who knows", async () => {
  const world = await sampleWorld();
  const app = await withParcelInHand(world);
  await typeProof(app);
  await app.press("I still have it");
  await app.see("You still have it");
  await app.see("Only this phone knows it");
  const again = onScreen(world, world.restarted());
  await again.see("parcels with you");
  await again.pressTab("Holding");
  await again.see("2 parcels with you");
  await again.see("Code used, still here");
  await again.press(/Code used, still here/);
  await again.press("Peter has it now");
  await again.see("Handed over");
});

test("the phone cannot store the right code: nobody is told to give, and trying again gives one record", async () => {
  const world = await sampleWorld();
  const app = await withParcelInHand(world);
  await app.settle();
  const { capacity } = world.device.disk;
  world.device.disk.capacity = 1;
  await typeProof(app);
  await app.see("Not saved. Do not give it yet");
  await app.see("The phone is full.");
  expect(app.text()).not.toContain("Now give it");
  world.device.disk.capacity = capacity;
  await app.press("Try again");
  await typeProof(app);
  await app.see("Now give it to Peter");
  expect(await count(world, "HANDOVER")).toBe(1);
});

test("with no network it works the same and says that it is not sent", async () => {
  const world = await sampleWorld();
  world.phone.setOnline(false);
  const app = await withParcelInHand(world);
  await typeProof(app);
  await app.see("Now give it to Peter");
  await app.see("Saved on this phone, not sent");
  await app.see("No network. 1 waiting.");
  expect(world.sync.events.size).toBe(2);
});

test("two quick presses on arrival write one arrival", async () => {
  const world = await sampleWorld();
  const app = onScreen(world);
  await app.pressTab("Holding");
  await app.press(/4820 5528 31074/);
  const door = await app.button("I am at the door");
  door.click();
  door.click();
  await app.see("Ask for Peter Kiprono");
  const visits = [...world.device.disk.records.keys()].filter((key) =>
    key.startsWith("app_visits"),
  );
  expect(visits).toHaveLength(1);
});

test("a refused position does not stop a hand-over, and the record says so", async () => {
  const world = await sampleWorld();
  world.phone.positionPermission = "BLOCKED";
  const app = await atPetersDoor(world);
  await app.see("The record says “position not recorded”.");
  await app.press("Scan the parcel");
  await app.show(PETER);
  await app.press("Peter types the digits");
  await typeProof(app);
  await app.see("Now give it to Peter");
  const given = (await world.device.provenEvents()).find(({ kind }) => kind === "HANDOVER");
  expect(given?.payload["position"]).toBeNull();
});

async function atBriansDoor(world: World) {
  const app = onScreen(world);
  await app.pressTab("Holding");
  await app.press(/4821 6640 55237/);
  await app.press("I am at the door");
  await app.see("The buyer pays the seller before the code");
  await app.press("Scan the parcel");
  await app.show(BRIAN);
  await app.see("They may open it and look first");
  return app;
}

test("with no network the buyer is asked not to pay, and no till is shown", async () => {
  const world = await sampleWorld();
  world.phone.setOnline(false);
  const app = await atBriansDoor(world);
  await app.press("Next: they pay the seller");
  await app.see("Do not let them pay yet");
  expect(app.text()).not.toContain("000 000");
  world.phone.setOnline(true);
  await app.see("000 000");
});

test("the buyer looks, then says they paid, and only the seller's answer opens the code", async () => {
  const world = await sampleWorld();
  const app = await atBriansDoor(world);
  expect(app.text()).not.toContain("types the digits");
  await app.press("Next: they pay the seller");
  await app.press("The buyer says they have paid");
  await app.see("The seller has not confirmed yet");
  expect(app.text()).not.toMatch(/Mark|Paid by|types the digits/);
  expect(await count(world, "PAYMENT_CLAIMED")).toBe(1);
  await world.arm("HANDOVER", "p-brian");
  await app.press("Look for the answer again");
  await app.see("The seller says you may hand over");
  await app.press(/Next|Scan/);
  await app.see("The last 4 digits of your phone number");
});

test("a rider who waited for a silent seller says so to a server that can read it", async () => {
  const world = await sampleWorld({ accepts: ["ATTEMPT_FAILED.visit"] });
  const app = await atBriansDoor(world);
  world.device.clock.now += 2 * 60_000;
  await app.press("Next: they pay the seller");
  await app.press("The buyer says they have paid");
  world.phone.elapsed += 16 * 60_000;
  await app.press("Go, and keep the parcel");
  await app.press("Next job");
  const events = await world.device.provenEvents();
  expect(events.at(-1)?.payload).toMatchObject({
    parcel_id: "p-brian",
    reason: "PAYMENT_NOT_ANSWERED",
    visit: { waited_ms: 18 * 60_000, left_because: null },
  });
});

test("an older server hears nothing it cannot read about a silent seller", async () => {
  const world = await sampleWorld();
  const app = await atBriansDoor(world);
  await app.press("Next: they pay the seller");
  await app.press("The buyer says they have paid");
  world.phone.elapsed += 16 * 60_000;
  await app.press("Go, and keep the parcel");
  await app.press("Next job");
  expect(await count(world, "ATTEMPT_FAILED")).toBe(0);
});

test("after a long wait the parcel is scanned once more before the code", async () => {
  const world = await sampleWorld();
  const app = await atBriansDoor(world);
  await app.press("Next: they pay the seller");
  await app.press("The buyer says they have paid");
  world.phone.elapsed += 10 * 60_000;
  await world.arm("HANDOVER", "p-brian");
  await app.press("Look for the answer again");
  await app.press(/Next|Scan/);
  await app.see("Point at the label");
});

test("not what they ordered: the record says that they refused, and the words stay on this phone", async () => {
  const world = await sampleWorld();
  const app = await atBriansDoor(world);
  await app.press("Not what they ordered");
  await app.see("It is not what I ordered");
  await app.press("Save it");
  await app.see("You still have it");
  const refused = (await world.device.provenEvents()).find(({ kind }) => kind === "ATTEMPT_FAILED");
  expect(refused?.payload).toEqual({
    parcel_id: "p-brian",
    leg_id: null,
    reason: "REFUSED",
  });
  expect(await count(world, "HANDOVER")).toBe(0);
});

test("a refusal goes to a server that reads it with how the rider heard it, and is not called a try", async () => {
  const world = await sampleWorld({ accepts: ["RECIPIENT_REFUSED.visit"] });
  const app = await atBriansDoor(world);
  await app.press("Not what they ordered");
  await app.see("It is not a try");
  expect(app.text()).not.toContain("It counts as one try");
  expect(app.text()).not.toContain("Kept on this phone");
  await app.see("They stood in front of me");
  await app.press("Save it");
  await app.see("You still have it");
  const refused = (await world.device.provenEvents()).find(
    ({ kind }) => kind === "RECIPIENT_REFUSED",
  );
  expect(refused?.payload).toMatchObject({
    parcel_id: "p-brian",
    reason: "NOT_ORDERED",
    visit: { met: true, left_because: null },
  });
  expect(await count(world, "ATTEMPT_FAILED")).toBe(0);
});

test("no check on this phone: nothing is asked of a walk, and the parcel stays", async () => {
  const world = await sampleWorld({ holds: ["p-brian", "p-peter", "p-dress"] });
  const app = onScreen(world);
  await app.pressTab("Holding");
  await app.press(/4821 7093 64412/);
  await app.press("I am at the door");
  await app.press("Scan the parcel");
  await app.show("4821709364412");
  await app.press(/types the digits/);
  await typeProof(app);
  await app.see("We cannot check this code here");
  await app.see("Do not walk away with anyone");
  await app.press("Go on, I keep the parcel");
  await app.pressTab("Holding");
  await app.see("3 parcels with you");
});

test("a job that ends while the buyer types is said after the answer, never in the middle", async () => {
  const change = { kind: "CANCELLED", atMs: at(14), takeTo: "Thika hub" } as const;
  let jobs = [peter, brian];
  const server = sampleServer(() => NOW);
  const work = async () => answered({ jobs, offers: [], blocked: null }, NOW);
  const world = await sampleWorld({ server: { ...server, jobs: { ...server.jobs, work } } });
  const app = await withParcelInHand(world);
  await app.type("44");
  jobs = [{ ...peter, change }, brian];
  world.phone.comeToFront();
  await app.settle();
  expect(app.text()).toContain("The last 4 digits of your phone number");
  await app.back();
  await app.see("Do not hand this over");
  await app.see("Thika hub");
});

test("an arrival that the full phone cannot keep is said, and the same press works later", async () => {
  const world = await sampleWorld();
  const app = onScreen(world);
  await app.pressTab("Holding");
  await app.press(/4820 5528 31074/);
  await app.settle();
  const { capacity } = world.device.disk;
  world.device.disk.capacity = 1;
  await app.press("I am at the door");
  await app.see("Nothing was saved.");
  world.device.disk.capacity = capacity;
  await app.press("Try again");
  await app.see("Ask for Peter Kiprono");
});

async function gaveIt(app: ReturnType<typeof onScreen>) {
  await typeProof(app);
  await app.press("Peter has it");
  await app.press("They say something is wrong");
}

test("the buyer gives it back at the door: on record with the rider again, and never delivered twice", async () => {
  const world = await sampleWorld();
  const app = await withParcelInHand(world);
  await gaveIt(app);
  await app.choose("It is damaged");
  await app.press("They give it back to me");
  await app.show(BRIAN);
  await app.see("What do they say?");
  expect(await count(world, "PUT_BACK")).toBe(0);
  await app.choose("It is damaged");
  await app.press("They give it back to me");
  await app.show(PETER);
  await app.see("You have it again");
  expect((await world.device.provenEvents()).at(-1)).toMatchObject({
    kind: "PUT_BACK",
    payload: { from_holder: { kind: "RECIPIENT" }, to_holder: { kind: "RIDER", id: "rider-1" } },
  });
  await app.press("Next job");
  await app.pressTab("Holding");
  await app.see("Came back. Do not deliver it");
  await app.press(/4820 5528 31074/);
  await app.see("Hand it in at the hub today");
  expect(app.text()).not.toContain("I am at the door");
  await app.press("Hand in at a shop");
  await app.see("Show the square for 1 parcel");
});

test("where the server cannot take that record, the app does not offer it", async () => {
  const server = { ...sampleServer(() => NOW), canTakeBackAtDoor: false };
  const app = await withParcelInHand(await sampleWorld({ server }));
  await gaveIt(app);
  await app.see("This app cannot take it back on record at a door yet");
  expect(app.text()).not.toContain("They give it back to me");
});

test("half an hour after the hand-over the door is no longer the place for it", async () => {
  const world = await sampleWorld();
  const app = await withParcelInHand(world);
  await typeProof(app);
  await app.press("Peter has it");
  world.device.clock.now += 31 * 60_000;
  await app.press("They say something is wrong");
  await app.see("This phone cannot take it back now");
});
