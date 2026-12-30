// @vitest-environment happy-dom
import { afterEach, expect, test, vi } from "vitest";

import { cleanup, onScreen } from "../../preview/onScreen";
import {
  DETAILS,
  MARY,
  OTHER_MARY,
  PETERS,
  ROSE,
  sampleShopServer,
  SHOP,
} from "../../preview/sample/shop";
import { at, NOW } from "../../preview/sample/work";
import { CODE, DIGITS, sampleWorld, type World } from "../../preview/sample/world";
import { answered } from "../work/answer";
import type { Answer } from "../work/answer";
import type { WhomToPay } from "../work/shopPorts";
import { notYetAvailable } from "../work/notYetAvailable";
import type { Actor } from "./people";

vi.mock("@noble/curves/ed25519.js", () => import("../offline/testing/nativeEd25519"));
afterEach(cleanup);

type App = ReturnType<typeof onScreen>;
const PETER = "4820552831074";
const MINUTE = 60_000;

const shopWorld = (options: Parameters<typeof sampleWorld>[0] = {}) =>
  sampleWorld({ shop: [MARY, ROSE], ...options });
const made = async ({ device }: World) =>
  (await device.provenEvents()).filter(({ idempotency_key: key }) => !key.startsWith("took"));
const kinds = async (world: World) => (await made(world)).map(({ kind }) => kind);

async function find(app: App, digits: string) {
  await app.press("A customer is here");
  await app.type(digits);
}

async function typeProof(app: App, code = CODE) {
  await app.type(DIGITS);
  await app.press("Next");
  await app.see("The code from the SMS");
  await app.type(code);
  await app.press("Check");
}

async function atTheCode(app: App) {
  await find(app, "31074");
  await app.press("Hand it to the customer");
  await app.press("Scan the parcel");
  await app.show(PETER);
  await app.press("Peter types the digits");
}

async function handedOver(app: App) {
  await atTheCode(app);
  await typeProof(app);
  await app.press("Peter has it");
  await app.see("Handed over");
}

test("a customer comes: five digits, the shelf, one scan, the code, and the next one", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await handedOver(app);
  await app.press("Next customer");
  await app.see("Here now");
  expect(app.effort).toEqual({ presses: 8, digits: 15, scans: 1 });
  expect(await kinds(world)).toEqual(["HANDOVER"]);
});

test("a parcel scanned on its shelf needs no digits of the label and no second scan", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await app.press("Scan");
  await app.show(PETER);
  await app.press("Hand it to the customer");
  await app.press("Peter types the digits");
  await typeProof(app);
  await app.press("Peter has it");
  await app.press("Next customer");
  expect(app.effort).toEqual({ presses: 7, digits: 10, scans: 1 });
});

test("each record keeps whose press it was, and the server is never told a name", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await app.press("Mary Akoth on duty");
  await app.press(/^Rose Akinyi/);
  await app.press("Go on without it");
  await app.see("Rose Akinyi on duty");
  await handedOver(app);
  const [event] = await made(world);
  const actor = await world.records.read<Actor>("app_by", event?.idempotency_key ?? "");
  expect(actor).toMatchObject({ personId: ROSE.id, name: ROSE.name });
  expect(JSON.stringify(event)).not.toMatch(/Rose|rose-1/);
});

test("after half an hour without a touch the app asks who is there, also between code and hand", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await atTheCode(app);
  await typeProof(app);
  await app.see("Now give it to Peter");
  world.device.clock.now += 31 * MINUTE;
  world.phone.comeToFront();
  await app.see("It may be in another hand now");
  await app.press(/^Rose Akinyi/);
  await app.press("Go on without it");
  await app.see("Peter");
  await app.see(/Does Peter have the parcel|Now give it to Peter/);
  await app.see("Rose Akinyi on duty");
});

test("nobody inherits the name from yesterday", async () => {
  const world = await shopWorld();
  world.device.clock.now = at(24 + 7, 30);
  const app = onScreen(world);
  await app.see("A new day. Who is here?");
});

test("two people with one name are told apart by the end of their numbers", async () => {
  const world = await shopWorld({ shop: [MARY, OTHER_MARY] });
  const app = onScreen(world);
  await app.press("Mary Akoth on duty");
  await app.see("Number ending 118");
  await app.see("Number ending 907");
});

test("who only looks can read everything and record nothing until a name is chosen", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await app.press("Mary Akoth on duty");
  await app.press("I only look");
  await app.see("Nobody on duty. Looking only");
  await find(app, "31074");
  await app.see("This parcel is here for a customer");
  await app.press("Hand it to the customer");
  await app.see("Choose your name first");
  await app.press(/^Mary Akoth/);
  await app.press("Go on without it");
  await app.see("Fetch it from the shelf");
});

test("without network nobody new can sign in, and those from before can take over", async () => {
  const world = await shopWorld();
  world.phone.setOnline(false);
  const app = onScreen(world);
  await app.press("Mary Akoth on duty");
  await app.see("New people need network");
  expect(app.text()).not.toContain("Someone else");
  await app.press(/^Rose Akinyi/);
  await app.see("Rose Akinyi on duty");
});

test("a customer who looks for the code is put on hold, keeps their time, and is served again", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await atTheCode(app);
  await app.press("They have no code");
  await app.press("On hold: serve someone else");
  await app.see("1 customer on hold");
  world.device.clock.now += 5 * MINUTE;
  await app.press(/customer on hold/);
  await app.see("Looks for the code. 14:12");
  await app.press(/^Peter Kiprono/);
  await app.see("Fetch it from the shelf");
  await app.press("Scan the parcel");
  await app.show(PETER);
  await app.press("Peter types the digits");
  await typeProof(app);
  await app.press("Peter has it");
  await app.press("Next customer");
  expect(app.text()).not.toContain("on hold");
});

test("two buyers of one name on hold are told apart by their parcels, never by a phone number", async () => {
  const named = DETAILS.map((one) => ({ ...one, person: "Achieng" }));
  const server = sampleShopServer(() => NOW, { parcels: async () => answered(named, NOW) });
  const app = onScreen(await shopWorld({ server }));
  for (const digits of ["31074", "55237"]) {
    await find(app, digits);
    await app.press("Hand it to the customer");
    await app.press("On hold: serve someone else");
  }
  await app.press(/customers on hold/);
  await app.see("Parcel ending 31074");
  await app.see("Parcel ending 55237");
});

test("a customer on hold who walked away leaves the list, and the parcel stays", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await find(app, "31074");
  await app.press("Hand it to the customer");
  await app.press("On hold: serve someone else");
  await app.press(/customer on hold/);
  await app.press("They left. Put it back on the shelf");
  await app.see("Nobody is on hold");
  expect(await kinds(world)).toEqual([]);
});

test("another parcel in the hand is seen before any code is typed", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await find(app, "31074");
  await app.press("Hand it to the customer");
  await app.press("Scan the parcel");
  await app.show("4821664055237");
  await app.see("back on its shelf");
  await app.press("The right one is not on its shelf");
  await app.see("Look here first");
});

test("the buyer pays the seller, goes on hold, and is served when the seller has answered", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await find(app, "55237");
  await app.press("Hand it to the customer");
  await app.press("Scan the parcel");
  await app.show("4821664055237");
  await app.press("Next: they pay the seller");
  await app.press("The buyer says they have paid");
  await app.press(/^On hold: serve someone else/);
  await app.press(/customer on hold/);
  await app.press(/^Brian Mutua/);
  await world.arm("HANDOVER", "p-brian");
  await app.press("Look for the answer again");
  await app.see("The seller says you may hand over");
  await app.press("Scan the parcel");
  await app.show("4821664055237");
  await app.press("Brian types the digits");
  await typeProof(app);
  await app.press("Brian has it");
  await app.see("Handed over");
  expect(await kinds(world)).toEqual(["PAYMENT_CLAIMED", "HANDOVER"]);
});

test("they do not want it: a record, no delivery, and it leaves with the next rider", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await find(app, "31074");
  await app.press("Hand it to the customer");
  await app.press("Scan the parcel");
  await app.show(PETER);
  await app.press("Not what they ordered");
  await app.choose("It is not what I ordered");
  await app.press("Next");
  await app.see("It goes back to the seller");
  const [event] = await made(world);
  expect(event).toMatchObject({ kind: "ATTEMPT_FAILED", payload: { reason: "REFUSED" } });
  await app.press("Next customer");
  await app.pressTab("Parcels");
  await app.see("Shelf Leaves");
});

test("a server that can read it hears why the buyer does not want it", async () => {
  const world = await shopWorld({ accepts: ["RECIPIENT_REFUSED"] });
  const app = onScreen(world);
  await find(app, "31074");
  await app.press("Hand it to the customer");
  await app.press("Scan the parcel");
  await app.show(PETER);
  await app.press("Not what they ordered");
  await app.choose("It is not what I ordered");
  await app.press("Next");
  await app.see("It goes back to the seller");
  const [event] = await made(world);
  expect(event).toMatchObject({
    kind: "RECIPIENT_REFUSED",
    payload: { parcel_id: "p-peter", reason: "NOT_ORDERED" },
  });
});

test("a buyer is shown nobody to pay while the server does not say whom", async () => {
  let answer: Answer<WhomToPay> = { state: "UNKNOWN" };
  const server = sampleShopServer(() => NOW, { payTo: async () => answer });
  const app = onScreen(await shopWorld({ server }));
  await find(app, "55237");
  await app.press("Hand it to the customer");
  await app.press("Scan the parcel");
  await app.show("4821664055237");
  await app.press("Next: they pay the seller");
  await app.see("Do not let them pay yet");
  expect(app.text()).not.toContain("000 000");
  const pay = { amount: "KES 500", kind: "TILL", number: "55 501", name: "Njeri" } as const;
  answer = answered({ pay, saidPaidAtMs: null }, NOW);
  expect(app.text()).not.toMatch(/no network/i);
  await app.press("Ask again");
  await app.see("55 501");
});

const SAID_AT = NOW - 4 * 60_000;

async function saidOnThePage() {
  let saidPaidAtMs: number | null = SAID_AT;
  const parcels = async () =>
    answered(
      DETAILS.map((one) => (one.owes === null ? one : { ...one, saidPaidAtMs })),
      NOW,
    );
  const world = await shopWorld({ server: sampleShopServer(() => NOW, { parcels }) });
  const answers = (now: number | null) => {
    saidPaidAtMs = now;
    world.phone.comeToFront();
  };
  return { world, answers };
}

test("the buyer said on their own page that they paid: it is seen, and it opens nothing", async () => {
  const { world, answers } = await saidOnThePage();
  const app = onScreen(world);
  await find(app, "55237");
  await app.see("Says they paid. The seller has not confirmed");
  await app.press("Hand it to the customer");
  await app.press("Scan the parcel");
  await app.show("4821664055237");
  await app.press("Next: they pay the seller");
  await app.see("The seller has not confirmed yet");
  expect(app.text()).not.toContain("000 000");
  expect(app.text()).not.toContain("The code from the SMS");
  expect(await kinds(world)).toEqual([]);
  answers(null);
  await app.see("The seller has not seen the money");
  expect(app.text()).not.toContain("Handed over");
});

test("a shelf that the server could not take yet is sent again with the same key, once", async () => {
  const sent: string[] = [];
  let isKnown = false;
  const shelve = async (parcelId: string, shelf: string | null, key: string) => {
    sent.push(`${parcelId} ${shelf} ${key}`);
    return isKnown
      ? answered(true as const, NOW)
      : ({ state: "REFUSED", code: "not_found", reference: null } as const);
  };
  const world = await shopWorld({ server: sampleShopServer(() => NOW, { shelve }) });
  const app = onScreen(world);
  await find(app, "31074");
  await app.press("Put it on a shelf");
  await app.press("B");
  await app.press("It is on the shelf");
  await app.settle();
  isKnown = true;
  world.phone.comeToFront();
  await app.settle();
  world.phone.comeToFront();
  await app.settle();
  expect(new Set(sent).size).toBe(1);
  expect(sent[0]).toMatch(/^p-peter B /);
  expect(sent.length).toBeGreaterThanOrEqual(2);
  const before = sent.length;
  world.phone.comeToFront();
  await app.settle();
  expect(sent).toHaveLength(before);
});

test("something is wrong after the hand-over: it comes back on record, apart from the others", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await handedOver(app);
  await app.press("They say something is wrong");
  await app.choose("It is empty, or something is missing");
  await app.press("They leave it here");
  await app.show("4821664055237");
  await app.see("What do they say?");
  expect(await kinds(world)).toEqual(["HANDOVER"]);
  await app.choose("It is empty, or something is missing");
  await app.press("They leave it here");
  await app.show(PETER);
  await app.see("It is back in the shop");
  await app.see("C7WT 34NP");
  const events = await made(world);
  expect(events.at(-1)).toMatchObject({
    kind: "PUT_BACK",
    payload: { item_inside: true, to_holder: { kind: "LOCATION", id: SHOP.id } },
  });
  await app.press("Next customer");
  await app.pressTab("Parcels");
  await app.see("Shelf Kept apart");
  await app.press(/4820 5528 31074/);
  await app.see("Nobody may have it or open it");
  expect(app.text()).not.toContain("Hand it to the customer");
});

test("before the phone dies: what to do, and a list to copy that names nobody", async () => {
  const app = onScreen(await shopWorld());
  await app.pressTab("More");
  await app.press(/^If a phone is dead/);
  await app.see("When the shop’s phone does not work");
  await app.press("Show the list to copy by hand");
  await app.see("31074");
  expect(app.text()).not.toMatch(/Peter|Brian|4820 5528/);
});

test("half an hour later this phone cannot take it back, and says who can help", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await handedOver(app);
  world.device.clock.now += 30 * MINUTE + 1;
  await app.press("They say something is wrong");
  await app.see("This phone cannot take it back now");
  expect(app.text()).not.toContain("They leave it here");
});

test("where the server cannot open a case, nobody is told that one is open", async () => {
  const server = { ...sampleShopServer(() => NOW), shop: notYetAvailable.shop };
  const world = await shopWorld({ server });
  const app = onScreen(world);
  await find(app, "31074");
  await app.see("This parcel is here for a customer");
  await app.press("Hand it to the customer");
  await app.press("Scan the parcel");
  await app.show(PETER);
  await app.press("the buyer types the digits");
  await typeProof(app);
  await app.press("the buyer has it");
  await app.press("They say something is wrong");
  await app.choose("It is damaged");
  await app.press("They keep it");
  await app.see("This app cannot open a case yet");
  expect(app.text()).not.toContain("A case is open");
});

test("a parcel that is not on its shelf stays on record and is asked about again", async () => {
  const world = await shopWorld({
    server: { ...sampleShopServer(() => NOW), shop: notYetAvailable.shop },
  });
  const app = onScreen(world);
  await find(app, "31074");
  await app.press("I cannot find it");
  await app.press("I still cannot find it");
  await app.see("Noted on this phone");
  await app.press("Done");
  await app.press(/^Look again for 31074/);
  await app.see("Not found on its shelf");
  await app.press("I found it");
  await app.see("Hand it to the customer");
});

test("a label that is on no list is not taken for one of ours", async () => {
  const app = onScreen(await shopWorld());
  await app.press("Scan");
  await app.show("4819883402760");
  await app.see("This phone does not know it");
});

test("digits that no parcel here has are answered with what to do", async () => {
  const app = onScreen(await shopWorld());
  await find(app, "00000");
  await app.see("No parcel here with these digits");
});

test("a parcel kept as evidence can go to nobody", async () => {
  const details = answered([{ ...PETERS, isKeptAsEvidence: true }], NOW);
  const server = sampleShopServer(() => NOW, { parcels: async () => details });
  const app = onScreen(await shopWorld({ server }));
  await find(app, "31074");
  await app.see("Nobody may have it or open it");
  expect(app.text()).not.toContain("Hand it to the customer");
});

test("a buyer who gives no reason is not said to have changed their mind", async () => {
  const world = await shopWorld({ accepts: ["RECIPIENT_REFUSED", "RECIPIENT_REFUSED.visit"] });
  const app = onScreen(world);
  await find(app, "31074");
  await app.press("Hand it to the customer");
  await app.press("Scan the parcel");
  await app.show(PETER);
  await app.press("Not what they ordered");
  expect(app.text()).not.toContain("How did they tell you?");
  await app.choose("They did not say");
  await app.press("Next");
  await app.see("It goes back to the seller");
  const [event] = await made(world);
  expect(event?.payload).toEqual({ parcel_id: "p-peter", reason: "NOT_SAID", visit: null });
});

/** Peter let Mary Wanjiku collect, and this server reads who came unless it is an earlier one. */
async function withCollector(accepts: unknown = ["HANDOVER.id_seen"]) {
  const named = { name: "Mary Wanjiku", sinceMs: at(9) };
  const list = DETAILS.map((one) => (one.parcelId === PETERS.parcelId ? { ...one, named } : one));
  const server = sampleShopServer(() => NOW);
  if (server.shop === null) throw new Error("no shop");
  const shop = { ...server.shop, parcels: async () => answered(list, NOW) };
  const world = await shopWorld({ accepts, server: { ...server, shop } });
  const app = onScreen(world);
  await app.settle();
  return { world, app };
}
const takenBy = async (world: World) => (await made(world)).at(-1)?.payload["taken_by"];

test("whom the buyer named is said with the parcel, and the record says since when, not who", async () => {
  const { world, app } = await withCollector();
  await find(app, "31074");
  await app.press("Hand it to the customer");
  await app.see("The buyer lets Mary Wanjiku collect it");
  await app.press("Someone else collects it");
  await app.see("Mary Wanjiku collects this");
  expect(app.text()).toContain("Write nothing down");
  expect(app.text()).not.toContain("may have changed this");
  await app.press("Mary Wanjiku, and I saw the ID");
  await app.show(PETER);
  await app.press("Peter types the digits");
  await typeProof(app);
  await app.see("Peter has it");
  expect(await takenBy(world)).toEqual({ who: "NAMED", named_since_ms: at(9), id_seen: true });
  expect(JSON.stringify(await made(world))).not.toContain("Wanjiku");
});

test("somebody else than the one who was named gets it with the code, and the record says so", async () => {
  const { world, app } = await withCollector();
  await app.press("Scan");
  await app.show(PETER);
  await app.press("Hand it to the customer");
  await app.see("The buyer lets Mary Wanjiku collect it");
  await app.press("Someone else collects it");
  await app.press("Someone else, without an ID");
  await typeProof(app);
  await app.see("Peter has it");
  expect(await takenBy(world)).toEqual({ who: "OTHER", named_since_ms: null, id_seen: false });
});

test("the buyer who comes after all presses nothing more, and the record says that it was them", async () => {
  const { world, app } = await withCollector();
  await app.press("Scan");
  await app.show(PETER);
  await app.press("Hand it to the customer");
  await app.press("Someone else collects it");
  await app.press("Back");
  await app.press("Peter types the digits");
  await typeProof(app);
  await app.see("Peter has it");
  expect(await takenBy(world)).toEqual({
    who: "RECIPIENT",
    named_since_ms: null,
    id_seen: null,
  });
});

test("where nobody was named nobody is asked, and the record does not say that the buyer came", async () => {
  const world = await shopWorld({ accepts: ["HANDOVER.id_seen"] });
  await handedOver(onScreen(world));
  expect(await takenBy(world)).toBeUndefined();
});

test("an earlier server is not sent who came, because it would set the hand-over aside", async () => {
  const { world, app } = await withCollector(["position_hash", "HANDOVER.taken_by"]);
  await app.press("Scan");
  await app.show(PETER);
  await app.press("Hand it to the customer");
  await app.press("Someone else collects it");
  await app.press("Mary Wanjiku, without an ID");
  await typeProof(app);
  await app.see("Peter has it");
  expect(await takenBy(world)).toBeUndefined();
});

test("without network the shop is told how old a name is, and an older server is not said to know", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await app.settle();
  world.phone.setOnline(false);
  await find(app, "31074");
  await app.press("Hand it to the customer");
  await app.press("Someone else collects it");
  await app.see("The buyer named nobody");
  await app.see("may have changed this since 14:12");
});
