// @vitest-environment happy-dom
import { afterEach, expect, test, vi } from "vitest";

import { cleanup, onScreen, squareOn } from "../../preview/onScreen";
import {
  COMING,
  DETAILS,
  DRESS as DRESS_PARCEL,
  KEVIN,
  MARY,
  PETERS,
  ROSE,
  sampleShopServer,
  SHOP,
  squareOf,
} from "../../preview/sample/shop";
import { NOW, RIDER } from "../../preview/sample/work";
import { sampleWorld, type World } from "../../preview/sample/world";
import { answered } from "../work/answer";
import type { Actor } from "./people";
import { readTicket, type Ticket, writeTicket } from "../work/ticket";

vi.mock("@noble/curves/ed25519.js", () => import("../offline/testing/nativeEd25519"));
afterEach(cleanup);

type App = ReturnType<typeof onScreen>;
const HANDOVER = "11111111-1111-4111-8111-111111111111";
const [DRESS, CLOTH, SHOES] = COMING.map(({ trackingNumber }) => trackingNumber) as [
  string,
  string,
  string,
];
const PETER = "4820552831074";

const shopWorld = (options: Parameters<typeof sampleWorld>[0] = {}) =>
  sampleWorld({ shop: [MARY, ROSE], ...options });
const transfers = async ({ device }: World) =>
  (await device.provenEvents())
    .filter(
      ({ kind, idempotency_key }) => kind === "TRANSFER" && !idempotency_key.startsWith("took"),
    )
    .map(({ payload }) => payload);

async function receive(app: App, scans: readonly string[], square = squareOf()) {
  await app.press("Scan");
  await app.show(square);
  await app.see("From Kevin Otieno");
  for (const label of scans) await app.show(label);
}

test("a shop takes three parcels in: one square, three labels, one press, one shelf", async () => {
  const world = await shopWorld();
  world.sync.judge = () => "applied";
  const app = onScreen(world);
  await receive(app, [DRESS, CLOTH, SHOES]);
  await app.press("I have these 3 parcels");
  await app.see("You have 3 parcels");
  await app.see("On record they are at this shop now");
  expect(app.text()).not.toMatch(/answers? for them/);
  await app.press("B");
  await app.press("They are on the shelf");
  await app.see("Here now");
  expect(app.effort).toEqual({ presses: 4, digits: 0, scans: 4 });

  const records = await transfers(world);
  expect(records.map(({ parcel_id: id }) => id)).toEqual(COMING.map(({ parcelId }) => parcelId));
  for (const record of records) {
    expect(record).toMatchObject({
      from_holder: { kind: "RIDER", id: KEVIN.id },
      to_holder: { kind: "LOCATION", id: SHOP.id },
      handover_id: HANDOVER,
    });
  }
  const [event] = (await world.device.provenEvents()).filter(
    ({ payload }) => payload["parcel_id"] === "p-dress",
  );
  const actor = await world.records.read<Actor>("app_by", event?.idempotency_key ?? "");
  expect(actor?.personId).toBe(MARY.id);
  await app.pressTab("Parcels");
  await app.see("5 parcels here");
  await app.press(/4821 7093 64412/);
  await app.see("Mary Akoth");
});

test("only what was scanned is on record, and what comes from elsewhere is refused with its reason", async () => {
  const details = answered(
    [
      ...DETAILS,
      {
        ...PETERS,
        parcelId: "p-cloth",
        trackingNumber: CLOTH,
        goesTo: { kind: "POINT" as const, name: "Thika hub" },
      },
    ],
    NOW,
  );
  const server = sampleShopServer(() => NOW, { parcels: async () => details });
  const world = await shopWorld({ server });
  const app = onScreen(world);
  await receive(app, [DRESS]);
  await app.see("1 of 3 scanned");
  await app.show(DRESS);
  await app.see("You have this one already");
  await app.show(PETER);
  await app.see("Not one of theirs");
  await app.show(CLOTH);
  await app.see("goes to Thika hub. They keep it");
  await app.press("I have this parcel");
  await app.see("You have 1 parcel");
  expect((await transfers(world)).map(({ parcel_id: id }) => id)).toEqual(["p-dress"]);
});

test("a square that gives nothing to this shop is not used", async () => {
  const app = onScreen(await shopWorld());
  await app.press("Scan");
  await app.show(squareOf({ step: "TAKEN" }));
  await app.see("This square says that parcels were taken");
  await app.show(squareOf({ from: { kind: "LOCATION", id: SHOP.id, name: SHOP.name } }));
  await app.see("This is your own square");
  await app.show("EL1/broken");
  await app.see("This square is not from our app");
  await app.show(DRESS);
  await app.see("This phone does not know 64412");
});

test("one parcel is taken off before the press, and stays with the rider", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await receive(app, [DRESS, CLOTH]);
  await app.press("Take one off: damaged, or not ours");
  await app.press(/4820 3316 49520/);
  await app.see("1 of 3 scanned");
  await app.press("I have this parcel");
  await app.see("You have 1 parcel");
  expect(await transfers(world)).toHaveLength(1);
});

test("without the rider's phone only somebody met before can be named", async () => {
  const world = await shopWorld({ arms: [["HANDOVER", "p-dress"]] });
  await world.records.write("app_parcels", "p-dress", DRESS_PARCEL);
  const app = onScreen(world);
  await app.pressTab("Riders");
  await app.press("A rider brings parcels");
  await app.press("Their phone is off");
  await app.see("This phone has met nobody yet");
  await world.records.write("app_state", "met", { met: [KEVIN] });
  const again = onScreen(world, world.restarted());
  await again.pressTab("Riders");
  await again.press("A rider brings parcels");
  await again.press("Their phone is off");
  await again.press("Kevin Otieno");
  await again.show(DRESS);
  await again.press("I have this parcel");
  await again.see("You have 1 parcel");
  expect((await transfers(world))[0]).toMatchObject({ from_holder: { id: KEVIN.id } });
});

test("closed between the record and the shelf, the parcel is here and has no shelf yet", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await receive(app, [DRESS]);
  await app.press("I have this parcel");
  await app.see("You have 1 parcel");
  await app.settle();
  const again = onScreen(world, world.restarted());
  await again.see("No shelf yet: 3");
});

test("a full phone takes nothing in, and trying again writes each parcel once", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await receive(app, [DRESS, CLOTH]);
  await app.settle();
  const { capacity } = world.device.disk;
  world.device.disk.capacity = 1;
  await app.press("I have these 2 parcels");
  await app.see("The phone is full");
  expect(await transfers(world)).toHaveLength(0);
  world.device.disk.capacity = capacity;
  await app.press("Try again");
  await app.see("You have 2 parcels");
  expect(await transfers(world)).toHaveLength(2);
});

/** What the phone shows, answered by the other side as its own phone would. */
const takenFrom = (shown: Ticket | null, from: Ticket["from"]) => {
  if (shown === null) throw new Error("no square on the screen");
  return writeTicket({ ...shown, step: "TAKEN", from });
};

const toRider = async (app: App) => {
  await app.pressTab("Riders");
  await app.press(/^Kevin Otieno/);
  await app.press("Show the square for 1 parcel");
  await app.see("Nothing is on record yet");
};

test("a rider takes a parcel: the shop's half is written when their phone says what was taken", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await toRider(app);
  const shown = readTicket(squareOn("They scan this square"));
  expect(shown).toMatchObject({ step: "GIVING", from: { id: SHOP.id } });
  expect(await transfers(world)).toHaveLength(0);
  await app.press("Scan their square");
  await app.show(squareOf({ step: "TAKEN" }));
  await app.see("Not the square for these");
  const older = "33333333-3333-4333-8333-333333333333";
  await app.show(takenFrom(shown && { ...shown, handoverId: older }, KEVIN));
  await app.see("Not the square for these");
  expect(await transfers(world)).toHaveLength(0);
  await app.show(takenFrom(shown, KEVIN));
  await app.see("Kevin Otieno has them");
  expect(await transfers(world)).toEqual([
    expect.objectContaining({
      parcel_id: "p-brian",
      to_holder: { kind: "RIDER", id: KEVIN.id },
      handover_id: shown?.handoverId,
    }),
  ]);
  await app.press("Done");
  await app.see("1 given to a rider, not confirmed");
});

test("the square can have the whole screen, and is the same one there", async () => {
  const app = onScreen(await shopWorld());
  await toRider(app);
  const small = squareOn("They scan this square");
  await app.press("Show it on the whole screen");
  await app.see("Close");
  const drawn = document.querySelectorAll('[aria-label="They scan this square"]');
  expect(drawn).toHaveLength(2);
  drawn[0]?.remove();
  expect(squareOn("They scan this square")).toBe(small);
});

test("with the rider's phone off the parcel stays on the shop's record, and the page says so", async () => {
  const world = await shopWorld();
  await world.records.write("app_state", "met", { met: [KEVIN] });
  const app = onScreen(world);
  await toRider(app);
  await app.press("Their phone is off");
  await app.press("Kevin Otieno");
  await app.see("Given, not confirmed");
  await app.see("they are on record with you");
});

test("a parcel that a customer waits for is asked about before it leaves", async () => {
  const world = await shopWorld();
  const app = onScreen(world);
  await app.pressTab("Riders");
  await app.press("A rider takes parcels");
  await app.check(/4820 5528 31074/);
  await app.see("Someone waits for this one");
  await app.press("Leave it here");
  const next = await app.button(/^Show the square/);
  expect(next.getAttribute("aria-disabled")).toBe("true");
});

test("a rider hands in at a shop, and takes from one, with the same squares", async () => {
  const world = await sampleWorld();
  world.sync.judge = () => "applied";
  const app = onScreen(world);
  await app.pressTab("Holding");
  await app.press("Hand in at a shop");
  await app.check(/4821 6640 55237/);
  await app.press("Show the square for 1 parcel");
  const shown = readTicket(squareOn("They scan this square"));
  expect(shown).toMatchObject({ from: { kind: "RIDER", id: RIDER.id, name: RIDER.name } });
  await app.press("Scan their square");
  const shop = { kind: "LOCATION", id: SHOP.id, name: SHOP.name } as const;
  await app.show(takenFrom(shown, shop));
  await app.see("Mama Njeri Shop has them");
  await app.press("Done");
  await app.press("Scan a parcel");
  await app.show(squareOf({ from: shop }));
  await app.see("From Mama Njeri Shop");
  await app.show(SHOES);
  await app.press("I have this parcel");
  await app.see("On record they are with you now");
  expect(await transfers(world)).toEqual([
    expect.objectContaining({ parcel_id: "p-brian", to_holder: { kind: "LOCATION", id: SHOP.id } }),
    expect.objectContaining({
      parcel_id: "p-shoes",
      from_holder: { kind: "LOCATION", id: SHOP.id },
    }),
  ]);
});

test("two riders are told that they cannot do it between themselves yet", async () => {
  const app = onScreen(await sampleWorld());
  await app.press("Scan a parcel");
  await app.show(squareOf({ from: { ...KEVIN, id: "rider-7" } }));
  await app.see("Two riders cannot do this yet");
});
