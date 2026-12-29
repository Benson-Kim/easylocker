// @vitest-environment happy-dom
// @vitest-environment-options { "settings": { "fetch": { "disableSameOriginPolicy": true } } }
import { afterEach, expect, test, vi } from "vitest";

import { cleanup, onScreen } from "../preview/onScreen";
import { sampleWorld } from "../preview/sample/world";
import { MemoryDisk } from "./offline/testing/memoryStore";
import { TestPhone } from "./offline/testing/phone";
import { NO_CIRCUMSTANCES } from "./offline/wire/payloads";
import { servicesFor } from "./app/services";
import { notYetAvailable } from "./work/notYetAvailable";

vi.mock("@noble/curves/ed25519.js", () => import("./offline/testing/nativeEd25519"));
afterEach(cleanup);

/**
 * The app as it is, against a server that really runs. `FIELD_REAL_SERVER` is the address of the
 * server and `FIELD_REAL_STEPS` that of whoever moves its clock and plays the other people.
 */
const server = process.env["FIELD_REAL_SERVER"];
const steps = process.env["FIELD_REAL_STEPS"];
const MINUTE = 60_000;

interface Shown {
  readonly items: readonly {
    readonly reason: string;
    readonly tries: string;
    readonly pay: string;
    readonly missing: readonly string[];
    readonly waited_ms: number | null;
    readonly calls: number | null;
    readonly left_because: string | null;
    readonly accuracy_m: number | null;
  }[];
}

async function step<Answer>(name: string, body: object = {}): Promise<Answer> {
  const answer = await fetch(`${steps}/${name}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const said: unknown = await answer.json();
  if (!answer.ok) throw new Error(`${name}: ${JSON.stringify(said)}`);
  return said as Answer;
}

const fresh = { bytes: (length: number) => crypto.getRandomValues(new Uint8Array(length)) };

/** A phone that nobody has used, on the clock of the server. */
async function newPhone() {
  const world = await sampleWorld({ server: notYetAvailable });
  const device = new TestPhone(new MemoryDisk(), fresh as never);
  const sameTime = async () => {
    device.clock.now = (await step<{ ms: number }>("now")).ms;
  };
  const pass = async (minutes: number) => {
    await step("advance", { minutes });
    world.phone.elapsed += minutes * MINUTE;
    await sameTime();
  };
  await sameTime();
  let isOnline = true;
  const environment = {
    ...world.environment,
    keys: device.keys,
    signingKeys: device.signingKeys,
    marker: device.marker,
    openStore: async () => ({ state: "OPEN", store: device.store }) as const,
    clock: device.clock,
    random: device.random,
    address: String(server),
    transport: undefined as never,
    fetch: ((url, init) =>
      isOnline ? fetch(url, init) : Promise.reject(new TypeError("no network"))) as typeof fetch,
  };
  const setOnline = (now: boolean) => {
    isOnline = now;
    world.phone.setOnline(now);
  };

  return { world, device, environment, pass, setOnline };
}

type NewPhone = Awaited<ReturnType<typeof newPhone>>;

async function signIn({ world, environment }: NewPhone, phone: string) {
  const app = onScreen(world, environment);
  await app.write("Your phone number", phone);
  await app.press("Send me a code");
  await app.see("may use this app");
  await app.type((await step<{ code: string }>("code")).code);
  await app.press("Check");
  return app;
}

async function newRider() {
  const fresh = await newPhone();
  const { world, environment, pass, setOnline } = fresh;
  const app = await signIn(fresh, (await step<{ phone: string }>("phone")).phone);
  await app.press("Use this phone");
  await app.press("Next");
  await app.press("I have read this");
  await app.press("Not now").catch(() => undefined);
  await app.see("You are holding nothing");
  cleanup();

  const take = async () => {
    const ready = await step<{ parcel: string; hub: string; rider: string }>("ready");
    const { start } = await servicesFor(environment, environment.address).start();
    if (start.state !== "READY") throw new Error(start.state);
    await start.core.record({
      kind: "TRANSFER",
      idempotencyKey: `took ${ready.parcel}`,
      payload: {
        ...NO_CIRCUMSTANCES,
        parcel_id: ready.parcel,
        leg_id: null,
        from_holder: { kind: "LOCATION", id: ready.hub },
        to_holder: { kind: "RIDER", id: ready.rider },
        handover_id: crypto.randomUUID(),
        grant_id: null,
      },
    });
    return ready.parcel;
  };
  const atTheDoor = async () => {
    const app = onScreen(world, environment);
    await app.pressTab("Holding");
    await app.press(/\d{4} \d{4} \d{5}/);
    await app.press("I am at the door");
    await app.press("Nobody here");
    await app.see("of 8 minutes");
    return app;
  };
  return { world, environment, pass, setOnline, take, atTheDoor };
}

const seen = async (parcel: string) => (await step<Shown>("visits", { parcel })).items;
const setAside = async () => {
  const { rows } = await step<{ rows: readonly (readonly string[])[] }>("events");
  return rows.filter(([, state]) => state === "quarantined");
};

test(
  "a real server keeps every visit as this app told it, in time and late",
  { timeout: 110_000 },
  async () => {
    const { world, environment, pass, setOnline, take, atTheDoor } = await newRider();

    const parcel = await take();
    let app = await atTheDoor();
    await pass(2);
    await app.press("I must leave");
    await app.see("It is not a try for the buyer");
    await app.choose("It is raining hard");
    await app.press("Save and leave");
    await app.see("It is on record as you said it.");
    await vi.waitFor(async () => expect(await seen(parcel)).toHaveLength(1), { timeout: 20_000 });
    cleanup();
    expect(await seen(parcel)).toMatchObject([
      { reason: "LEFT_EARLY", left_because: "RAIN", waited_ms: 2 * MINUTE, pay: "NOT_DUE" },
    ]);
    const spot = await world.phone.position.read();
    expect((await seen(parcel))[0]?.accuracy_m).toBe(spot?.accuracy_m);
    const { rows } = await step<{ rows: readonly (readonly string[])[] }>("events");
    expect(JSON.stringify(rows)).not.toContain(String(spot?.lat_e7));

    await pass(30);
    app = await atTheDoor();
    await pass(9);
    setOnline(false);
    await app.press("Record: nobody answered");
    await app.press("Save it");
    await app.see("You still have it");
    cleanup();
    await step("desk_takes", { parcel });
    expect(await seen(parcel)).toHaveLength(1);
    setOnline(true);
    app = onScreen(world, environment);
    await app.settle();
    await vi.waitFor(async () => expect(await seen(parcel)).toHaveLength(2), { timeout: 20_000 });
    expect((await seen(parcel))[0]).toMatchObject({
      reason: "NOT_ANSWERING",
      waited_ms: 9 * MINUTE,
      calls: 0,
      tries: "SAME_VISIT",
      pay: "DUE",
      missing: [],
    });
    expect(await step("tries", { parcel })).toEqual({ tries: [0, 1] });
    expect(await setAside()).toEqual([]);
  },
);

test(
  "a rider reads on the phone what a real server has of a visit and whether it counts",
  { timeout: 110_000 },
  async () => {
    const { world, environment, pass, take, atTheDoor } = await newRider();
    const parcel = await take();
    let app = await atTheDoor();
    await pass(2);
    await app.press("I must leave");
    await app.choose("It is raining hard");
    await app.press("Save and leave");
    await vi.waitFor(async () => expect(await seen(parcel)).toHaveLength(1), { timeout: 20_000 });
    cleanup();
    await pass(31);
    app = await atTheDoor();
    await pass(9);
    await app.press("Record: nobody answered");
    await app.press("Save it");
    await vi.waitFor(async () => expect(await seen(parcel)).toHaveLength(2), { timeout: 20_000 });
    cleanup();

    app = onScreen(world, environment);
    await app.pressTab("More");
    await app.press("My visits and pay");
    await app.see("Counts for your pay");
    await app.press(/^Not counted for your pay/);
    await app.see("You left before the waiting time was over");
    expect(app.text()).toContain("2 min");
    expect(app.text()).toContain("8 min");
    await app.press("Back");
    await app.press(/^Counts for your pay/);
    await app.see("It is paid as you agreed");
    expect(app.text()).toContain("9 min");
  },
);

test(
  "danger is heard by any server, also by one that cannot read a whole stop",
  { timeout: 110_000 },
  async () => {
    const { take, atTheDoor } = await newRider();
    const parcel = await take();
    const app = await atTheDoor();
    await app.press("Not safe: leave now");
    await app.see("It is saved: “not safe”");
    await vi.waitFor(
      async () => expect(await step("tries", { parcel })).toEqual({ tries: [0, 1] }),
      { timeout: 20_000 },
    );
    expect(await setAside()).toEqual([]);
  },
);

test(
  "a real server hears a refusal at the door as one, pays the visit and costs the buyer no try",
  { timeout: 110_000 },
  async () => {
    const { take, atTheDoor } = await newRider();
    const parcel = await take();
    const app = await atTheDoor();
    await app.press("They do not want it");
    await app.choose("They did not say");
    await app.choose("They stood in front of me");
    await app.press("Next");
    await app.see("It is not a try");
    await app.press("Save it");
    await app.see("You still have it");
    await vi.waitFor(async () => expect(await seen(parcel)).toHaveLength(1), { timeout: 20_000 });
    expect(await seen(parcel)).toMatchObject([
      { reason: "REFUSED", tries: "NOT_COUNTED", pay: "DUE" },
    ]);
    expect(await step("tries", { parcel })).toEqual({ tries: [0, 0] });
    expect(await step("status", { parcel })).toMatchObject({
      status: "IN_TRANSIT",
      refusal_reason: "NOT_SAID",
      refusal_in_doubt: false,
    });
    expect(await textAbout(parcel, /refused parcel/)).toMatch(/Call .+ by .+, or it goes back/);
    await onPage(parcel, "POST", "/not-refused");
    expect(await step("status", { parcel })).toMatchObject({ refusal_in_doubt: true });
    expect(await setAside()).toEqual([]);
  },
);

/** A shop's phone that nobody has used, with one parcel on its way to its counter. */
async function newShop() {
  const shopPhone = await newPhone();
  const { world, environment } = shopPhone;
  const { phone, place } = await step<{ phone: string; place: string }>("shop");
  const app = await signIn(shopPhone, phone);
  await app.press("Yes, this is our shop");
  await app.press("Use this phone");
  await app.press("Next");
  await app.press("I have read this");
  await app.press(/^Duka la Kona owner/);
  await app.see("on duty");
  cleanup();

  const takeIn = async () => {
    const coming = await step<{ parcel: string; rider: string; number: string }>("for_shop");
    const { start } = await servicesFor(environment, environment.address).start();
    if (start.state !== "READY") throw new Error(start.state);
    await start.core.record({
      kind: "TRANSFER",
      idempotencyKey: `took ${coming.parcel}`,
      payload: {
        ...NO_CIRCUMSTANCES,
        parcel_id: coming.parcel,
        leg_id: null,
        from_holder: { kind: "RIDER", id: coming.rider },
        to_holder: { kind: "LOCATION", id: place },
        handover_id: crypto.randomUUID(),
        grant_id: null,
      },
    });
    return { ...coming, core: start.core };
  };
  return { world, environment, takeIn };
}

/** The buyer's browser, on their own page. */
const onPage = <Answer,>(parcel: string, method: "GET" | "POST", path: string, send?: object) =>
  step<Answer>("page", { parcel, method, path, send });

/** The last text to the buyer's phone with these words. It names its parcel by the end of the number. */
async function textAbout(parcel: string, words: RegExp): Promise<string> {
  const { texts } = await step<{ texts: readonly string[] }>("texts");
  const { tracking_number: number } = await step<{ tracking_number: string }>("status", { parcel });
  const text = texts.filter((one) => one.includes(number.slice(-5)) && words.test(one)).at(-1);
  if (text === undefined) throw new Error(`no text with ${String(words)}: ${texts.join(" | ")}`);
  return text;
}

const digitsIn = (text: string) => /\b\d{6}\b/.exec(text)?.[0] ?? "";

test(
  "a buyer lets somebody collect, the shop reads the name, and the code from the SMS opens it",
  { timeout: 110_000 },
  async () => {
    const { world, environment, takeIn } = await newShop();
    const { parcel, number, core } = await takeIn();
    expect((await core.sync()).outcome).toBe("IN_SYNC");
    const code = digitsIn(await textAbout(parcel, /\b\d{6}\b/));

    await onPage(parcel, "POST", "/phone-checks", { wish: "other_collector" });
    const proof = digitsIn(await textAbout(parcel, /on our page to/));
    await onPage(parcel, "POST", "/phone-checks/answer", { code: proof });
    await onPage(parcel, "POST", "/collector", { name: "Mary Wanjiku" });
    expect(await textAbout(parcel, /somebody else collect/)).not.toContain("Mary");

    const app = onScreen(world, environment);
    await app.pressTab("Parcels");
    await vi.waitFor(() => expect(app.text()).toContain("Achieng"), { timeout: 20_000 });
    await app.press("Scan");
    await app.show(number);
    await app.press("Hand it to the customer");
    await app.see("The buyer lets Mary Wanjiku collect it");
    await app.press("Someone else collects it");
    await app.see("Mary Wanjiku collects this");
    await app.press("It is Mary Wanjiku, with the digits and the code");
    await app.type("5678");
    await app.press("Next");
    await app.see("The code from the SMS");
    await app.type(code);
    await app.press("Check");
    await app.press("Achieng has it");
    await app.see("Handed over");
    const status = async () => (await step<{ status: string }>("status", { parcel })).status;
    await vi.waitFor(async () => expect(await status()).toBe("DELIVERED"), { timeout: 20_000 });
    const { steps: story } = await onPage<{ steps: readonly { kind: string }[] }>(
      parcel,
      "GET",
      "/parcel",
    );
    expect(story[0]?.kind).toBe("HANDED_OVER");
    expect(await textAbout(parcel, /collected parcel/)).toMatch(/Mary Wanjiku .+ as you allowed/);
    const { rows } = await step<{ rows: readonly (readonly string[])[] }>("events");
    expect(JSON.stringify(rows)).not.toMatch(new RegExp(`Wanjiku|${code}`));
    expect(await setAside()).toEqual([]);
  },
);

test(
  "a real shop finds a parcel by its shelf, and says when it is missing and when it turned up",
  { timeout: 110_000 },
  async () => {
    const { world, environment, takeIn } = await newShop();
    const { parcel, number } = await takeIn();
    let app = onScreen(world, environment);
    const find = async () => {
      await app.press("Scan");
      await app.show(number);
      await app.see("Achieng");
    };
    const listed = () => {
      expect(app.text()).toContain("Achieng");
    };
    await app.pressTab("Parcels");
    await vi.waitFor(listed, { timeout: 20_000 });
    await find();
    expect(app.text()).not.toMatch(/Otieno|0712/);
    await app.press("Put it on a shelf");
    await app.press("B");
    await app.press("It is on the shelf");
    const shelf = async () =>
      (await step<{ items: readonly { shelf: string | null }[] }>("list", { place: "HERE" }))
        .items[0]?.shelf;
    await vi.waitFor(async () => expect(await shelf()).toBe("B"), { timeout: 20_000 });
    cleanup();

    app = onScreen(world, environment);
    await app.pressTab("Parcels");
    await vi.waitFor(listed, { timeout: 20_000 });
    await find();
    await app.press("I cannot find it");
    await app.press("I still cannot find it");
    const cases = async () =>
      (await step<{ items: readonly { kind: string; status: string }[] }>("cases", { parcel }))
        .items;
    await vi.waitFor(async () => expect(await cases()).toHaveLength(1), { timeout: 20_000 });
    const { items: said } = await step<{ items: readonly { number: string }[] }>("reports", {
      parcel,
    });
    await app.see(said[0]?.number ?? "no number");
    await app.press("Done");
    await app.press(/^Look again for/);
    await app.press("I found it");
    await vi.waitFor(async () => expect((await cases())[0]?.status).toBe("resolved"), {
      timeout: 20_000,
    });
    expect(await setAside()).toEqual([]);
  },
);
