// @vitest-environment happy-dom
// @vitest-environment-options { "settings": { "fetch": { "disableSameOriginPolicy": true } } }
import { afterEach, expect, test, vi } from "vitest";

import { cleanup, onScreen, squareOn } from "../preview/onScreen";
import { sampleWorld } from "../preview/sample/world";
import { MemoryDisk } from "./offline/testing/memoryStore";
import { TestPhone } from "./offline/testing/phone";
import { NO_CIRCUMSTANCES } from "./offline/wire/payloads";
import { servicesFor } from "./app/services";
import { AppRecords } from "./work/appRecords";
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
  await step("morning");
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

  return { world, device, environment, pass, sameTime, setOnline };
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
  const { world, environment } = fresh;
  const app = await signIn(fresh, (await step<{ phone: string }>("phone")).phone);
  await app.press("Use this phone");
  await app.press("Next");
  await app.press("I have read this");
  await app.press("Not now").catch(() => undefined);
  await app.see("You are holding nothing");
  cleanup();

  const take = async () => (await takeOne()).parcel;
  const takeOne = async () => {
    const ready = await step<{ parcel: string; hub: string; rider: string; number: string }>(
      "ready",
    );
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
    return ready;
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
  return { ...fresh, take, takeOne, atTheDoor };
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

/** The rider gives a parcel away without the pages, as their app would record it. */
async function gives(
  { environment }: Pick<NewPhone, "environment">,
  payload: Record<"parcel" | "rider", string>,
  to: { readonly kind: "LOCATION" | "RIDER"; readonly id: string },
) {
  const { start } = await servicesFor(environment, environment.address).start();
  if (start.state !== "READY") throw new Error(start.state);
  const handover = crypto.randomUUID();
  await start.core.record({
    kind: "TRANSFER",
    idempotencyKey: handover,
    payload: {
      ...NO_CIRCUMSTANCES,
      parcel_id: payload.parcel,
      leg_id: null,
      from_holder: { kind: "RIDER", id: payload.rider },
      to_holder: to,
      handover_id: handover,
      grant_id: null,
    },
  });
  return { core: start.core, handover };
}

test(
  "a rider hears that the hub confirmed a hand-in, and that our staff put a parcel elsewhere",
  { timeout: 110_000 },
  async () => {
    const rider = await newRider();
    const { world, environment, pass, takeOne } = rider;
    const given = await takeOne();
    const { core, handover } = await gives(rider, given, { kind: "LOCATION", id: given.hub });
    expect((await core.sync()).outcome).toBe("IN_SYNC");
    let app = onScreen(world, environment);
    await app.pressTab("Holding");
    await app.see("Unconfirmed");
    cleanup();

    await step("desk_takes", { parcel: given.parcel, handover });
    await pass(3);
    const kept = await takeOne();
    app = onScreen(world, environment);
    await app.pressTab("Holding");
    await vi.waitFor(() => expect(app.text()).not.toContain("Unconfirmed"), { timeout: 20_000 });
    expect(app.text()).toContain(kept.number.slice(-5));
    cleanup();

    await step("correct", { parcel: kept.parcel });
    await pass(24 * 60);
    app = onScreen(world, environment);
    await app.see(/is on record with someone else now/);
    expect(app.text()).toContain("Our office wrote it down");
    await app.pressTab("Holding");
    await app.see("You are holding nothing");
    await app.pressTab("Today");
    await app.press("I have read this");
    await app.settle();
    expect(app.text()).not.toContain("someone else now");
    expect(await setAside()).toEqual([]);
  },
);

test(
  "a phone that never got the answer learns that its record was refused, and does not call it done",
  { timeout: 110_000 },
  async () => {
    const rider = await newRider();
    const { world, environment, takeOne } = rider;
    const mine = await takeOne();
    let isLost = true;
    const losing: typeof fetch = async (url, init) => {
      const answer = await environment.fetch(url, init);
      if (isLost && String(url).endsWith("/device-events")) {
        isLost = false;
        throw new TypeError("the answer was lost on the way");
      }
      return answer;
    };
    const lossy = { ...environment, fetch: losing };
    const stranger = { kind: "RIDER", id: crypto.randomUUID() } as const;
    await gives({ environment: lossy }, mine, stranger);
    const app = onScreen(world, lossy);
    await app.pressTab("More");
    await app.press("My record");
    await app.see("Not accepted");
    expect(isLost).toBe(false);
  },
);

/** A shop's phone that nobody has used, with one parcel on its way to its counter. */
async function newShop(more: object = {}) {
  const shopPhone = await newPhone();
  const { world, environment } = shopPhone;
  const { phone, place, colleague } = await step<{
    phone: string;
    place: string;
    colleague?: string;
  }>("shop", more);
  const app = await signIn(shopPhone, phone);
  await app.press("Yes, this is our shop");
  await app.press("Use this phone");
  await app.press("Next");
  await app.press("I have read this");
  await app.press(/^Duka la Kona owner/);
  await app.see("on duty");
  cleanup();

  const coming = (more: object = {}) =>
    step<{ parcel: string; rider: string; number: string }>("for_shop", more);
  const takeIn = async (more: object = {}, known?: Awaited<ReturnType<typeof coming>>) => {
    const one = known ?? (await coming(more));
    const handover = crypto.randomUUID();
    const { start } = await servicesFor(environment, environment.address).start();
    if (start.state !== "READY") throw new Error(start.state);
    await start.core.record({
      kind: "TRANSFER",
      idempotencyKey: `took ${one.parcel}`,
      payload: {
        ...NO_CIRCUMSTANCES,
        parcel_id: one.parcel,
        leg_id: null,
        from_holder: { kind: "RIDER", id: one.rider },
        to_holder: { kind: "LOCATION", id: place },
        handover_id: handover,
        grant_id: null,
      },
    });
    return { ...one, handover, core: start.core };
  };
  /** The app with this parcel in the hand and its buyer at the counter. */
  const serve = async (number: string) => {
    const app = onScreen(world, environment);
    await app.pressTab("Parcels");
    await vi.waitFor(() => expect(app.text()).toContain("Achieng"), { timeout: 20_000 });
    await app.press("Scan");
    await app.show(number);
    await app.press("Hand it to the customer");
    return app;
  };
  return { ...shopPhone, coming, takeIn, serve, place, colleague };
}

interface Seen {
  readonly on_duty: { readonly person_id: string; readonly checked_by: string | null } | null;
}

test(
  "two people change over with a number, and support reads how each showed who they are",
  { timeout: 110_000 },
  async () => {
    const shop = await newShop({ colleague: "Rose Akinyi" });
    const { world, device, environment, takeIn, place, colleague, sameTime } = shop;
    const { parcel, core } = await takeIn();
    await core.sync();

    /** A record from a clock that is ahead, because a person has to look at that one. */
    const makes = async () => {
      device.clock.now += 60 * MINUTE;
      const { start } = await servicesFor(environment, environment.address).start();
      if (start.state !== "READY") throw new Error(start.state);
      const key = crypto.randomUUID();
      await start.core.record({
        kind: "TRANSFER",
        idempotencyKey: key,
        payload: {
          ...NO_CIRCUMSTANCES,
          parcel_id: parcel,
          leg_id: null,
          from_holder: { kind: "LOCATION", id: place },
          to_holder: { kind: "RIDER", id: crypto.randomUUID() },
          handover_id: key,
          grant_id: null,
        },
      });
      await sameTime();
      expect((await start.core.sync()).outcome).toBe("IN_SYNC");
    };
    const change = async (steps: (app: ReturnType<typeof onScreen>) => Promise<unknown>) => {
      const app = onScreen(world, environment);
      await app.press(/on duty$/);
      await steps(app);
      await app.settle();
      cleanup();
      await makes();
    };

    await change(async (app) => {
      await app.press("Someone else");
      await app.write("Your phone number", colleague ?? "");
      await app.press("Send me a code");
      await app.see("may use this app");
      await app.type((await step<{ code: string }>("code")).code);
      await app.press("Check");
      await app.see("choose 4 digits that only you know");
      for (const label of ["Next", "Keep this number"]) {
        await app.type("6284");
        await app.press(label);
      }
      await app.see("Rose Akinyi on duty");
    });
    await change(async (app) => {
      await app.press(/^Duka la Kona owner/);
      await app.press("Go on without it");
      await app.see("Duka la Kona owner on duty");
    });
    await change(async (app) => {
      await app.press(/^Rose Akinyi/);
      await app.type("1357");
      await app.press("Check");
      await app.see("That is not it");
      await app.type("6284");
      await app.press("Check");
      await app.see("Rose Akinyi on duty");
    });

    const { items } = await step<{ items: readonly { id: string; created_at: string }[] }>(
      "cases",
      { parcel },
    );
    const read = await Promise.all(
      items.map(({ id }) =>
        as<{ events: readonly (Seen & { sequence: number })[] }>(
          "support",
          "GET",
          `/custody-exceptions/${id}`,
        ),
      ),
    );
    const seenThen = read
      .flatMap(({ events }) => events)
      .sort((a, b) => a.sequence - b.sequence)
      .map(({ on_duty }) => on_duty);
    expect(seenThen.map((one) => one?.checked_by)).toEqual(["SIGN_IN", null, "PIN"]);
    expect(seenThen[0]?.person_id).toBe(seenThen[2]?.person_id);
    expect(seenThen[1]?.person_id).not.toBe(seenThen[0]?.person_id);
    const { rows } = await step<{ rows: readonly (readonly string[])[] }>("events");
    expect(JSON.stringify(rows)).not.toMatch(/6284|1357/);
  },
);

/** The buyer's browser, on their own page. */
const onPage = <Answer,>(parcel: string, method: "GET" | "POST", path: string, send?: object) =>
  step<Answer>("page", { parcel, method, path, send });

/** The last text to the buyer's phone with these words. It names its parcel by the end of the number. */
async function textAbout(parcel: string, words: RegExp, to = "buyer"): Promise<string> {
  const { texts } = await step<{ texts: readonly string[] }>("texts", { to });
  const { tracking_number: number } = await step<{ tracking_number: string }>("status", { parcel });
  const text = texts.filter((one) => one.includes(number.slice(-5)) && words.test(one)).at(-1);
  if (text === undefined) throw new Error(`no text with ${String(words)}: ${texts.join(" | ")}`);
  return text;
}

const typeProof = async (app: ReturnType<typeof onScreen>, code: string) => {
  await app.type("5678");
  await app.press("Next");
  await app.see("The code from the SMS");
  await app.type(code);
  await app.press("Check");
};

interface ParcelNow {
  readonly status: string;
  readonly refusal_in_doubt: boolean;
  readonly buyer_may_object_until: string | null;
  readonly handoffs: readonly {
    readonly movement: string;
    readonly occurred_at: string;
    readonly unconfirmed: boolean;
    readonly from_party: { readonly kind: string };
    readonly to_party: { readonly kind: string };
  }[];
}
const now = (parcel: string) => step<ParcelNow>("status", { parcel });
const isDelivered = (parcel: string) =>
  vi.waitFor(async () => expect((await now(parcel)).status).toBe("DELIVERED"), { timeout: 20_000 });

/** One request of the seller or of our own staff. */
const as = <Answer,>(who: string, method: "GET" | "POST", path: string, send?: object) =>
  step<Answer>("as", { who, method, path, send });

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
    await app.press("Mary Wanjiku, and I saw the ID");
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
    expect(rows).toContainEqual(expect.arrayContaining(["ON_DUTY", "applied"]));
    expect(await setAside()).toEqual([]);
  },
);

test(
  "a refusal at the shop that the buyer denies waits for a person, and then they get their parcel",
  { timeout: 110_000 },
  async () => {
    const { takeIn, serve } = await newShop();
    const { parcel, number, core } = await takeIn();
    await core.sync();
    const code = digitsIn(await textAbout(parcel, /\b\d{6}\b/));
    let app = await serve(number);
    await app.press("Not what they ordered");
    await app.choose("It is not what I ordered");
    await app.press("Next");
    await app.see("It goes back to the seller");
    await vi.waitFor(async () => expect((await now(parcel)).status).toBe("EXPIRED"), {
      timeout: 20_000,
    });
    cleanup();
    expect(await textAbout(parcel, /refused parcel/)).toMatch(/or it goes back/);

    await onPage(parcel, "POST", "/not-refused");
    await step("advance", { minutes: 90 });
    await step("work");
    expect(await now(parcel)).toMatchObject({ status: "EXPIRED", refusal_in_doubt: true });
    const path = `/custody-exceptions?parcel_id=${parcel}&kind=refusal_in_doubt`;
    const { items } = await as<{ items: readonly { id: string; version: number }[] }>(
      "support",
      "GET",
      path,
    );
    const [task] = items;
    await as("support", "POST", `/custody-exceptions/${task?.id}/resolve`, {
      version: task?.version,
      ruling: "resumed",
      resolution: "The buyer wants it",
    });
    expect(await now(parcel)).toMatchObject({ status: "AT_POINT", refusal_in_doubt: false });

    app = await serve(number);
    await app.press("Achieng types the digits");
    await typeProof(app, code);
    await app.press("Achieng has it");
    await app.see("Handed over");
    await isDelivered(parcel);
    expect(await setAside()).toEqual([]);
  },
);

test(
  "a shop without network from the arrival to the hand-over serves its buyer, and the server has it all after",
  { timeout: 110_000 },
  async () => {
    const { world, device, environment, setOnline, pass, coming, takeIn } = await newShop();
    const expected = await coming();
    onScreen(world, environment);
    const { parcel, number } = expected;
    await vi.waitFor(
      async () => {
        const list = await new AppRecords(device.store).read("app_state", "shop_details");
        expect(JSON.stringify(list)).toContain(parcel);
      },
      { timeout: 20_000 },
    );
    cleanup();
    setOnline(false);
    const { handover } = await takeIn({}, expected);
    await step("rider_gives", { parcel, handover });
    expect((await now(parcel)).status).toBe("AT_POINT");
    const code = digitsIn(await textAbout(parcel, /\b\d{6}\b/));

    await pass(30);
    const app = onScreen(world, environment);
    await app.press("Scan");
    await app.show(number);
    await app.press("Hand it to the customer");
    await app.press("Achieng types the digits");
    await typeProof(app, code);
    await app.press("Achieng has it");
    await app.see("Handed over");
    const { ms: gaveAtMs } = await step<{ ms: number }>("now");
    cleanup();
    await pass(240);
    expect((await now(parcel)).status).toBe("AT_POINT");

    setOnline(true);
    onScreen(world, environment);
    await isDelivered(parcel);
    const { handoffs } = await now(parcel);
    const last = handoffs.at(-1);
    expect(last).toMatchObject({ movement: "HANDOVER", unconfirmed: false });
    expect(Date.parse(last?.occurred_at ?? "")).toBe(gaveAtMs);
    expect(handoffs.filter(({ unconfirmed }) => unconfirmed)).toEqual([]);
    const { items } = await step<{ items: readonly unknown[] }>("cases", { parcel });
    expect(items).toEqual([]);
    expect(await setAside()).toEqual([]);
  },
);

test(
  "a hand-over that does not fit is not shown as settled, and lets nobody off",
  { timeout: 110_000 },
  async () => {
    const { world, environment, setOnline, takeIn, serve } = await newShop();
    const { parcel, number, core } = await takeIn();
    await core.sync();
    const code = digitsIn(await textAbout(parcel, /\b\d{6}\b/));
    let app = onScreen(world, environment);
    await app.pressTab("Parcels");
    await vi.waitFor(() => expect(app.text()).toContain("Achieng"), { timeout: 20_000 });
    cleanup();
    setOnline(false);
    await step("desk_takes", { parcel, from: "shop" });

    app = await serve(number);
    await app.press("Achieng types the digits");
    await typeProof(app, code);
    await app.press("Achieng has it");
    await app.see("Handed over");
    await app.see("Saved on this phone, not sent");
    setOnline(true);
    await vi.waitFor(() => expect(app.text()).toContain("has not settled it yet"), {
      timeout: 20_000,
    });
    expect(app.text()).toContain("Unconfirmed");
    expect(app.text()).not.toMatch(/no longer (with the shop|answer for)/);
    expect((await now(parcel)).status).not.toBe("DELIVERED");
  },
);

test(
  "the seller answers late about the money, and the shop serves the buyer who waited",
  { timeout: 110_000 },
  async () => {
    const { world, environment, takeIn, serve } = await newShop();
    const { parcel, number, core } = await takeIn({ pay: "500" });
    await core.sync();
    await step("work");
    let app = await serve(number);
    await app.press("Next: they pay the seller");
    await app.see("55501");
    await app.press("The buyer says they have paid");
    await app.press(/^On hold: serve someone else/);
    const claimed = () =>
      as<{ status: string; version: number }>("seller", "GET", `/pay-on-delivery/${parcel}`);
    await vi.waitFor(async () => expect((await claimed()).status).toBe("CLAIMED_PAID"), {
      timeout: 20_000,
    });
    cleanup();
    await step("advance", { minutes: 75 });
    await step("work");
    const { version } = await claimed();
    await as("seller", "POST", `/pay-on-delivery/${parcel}/confirm`, { version });
    const code = digitsIn(await textAbout(parcel, /\b\d{6}\b/));

    app = onScreen(world, environment);
    await app.press(/customer on hold/);
    await app.press(/^Achieng/);
    await app.see("The seller says you may hand over");
    await app.press("Scan the parcel");
    await app.show(number);
    await app.press("Achieng types the digits");
    await typeProof(app, code);
    await app.press("Achieng has it");
    await app.see("Handed over");
    await isDelivered(parcel);
    expect(await setAside()).toEqual([]);
  },
);

test(
  "the buyer says on their own page that they paid, and the shop sees it and gives nothing out",
  { timeout: 110_000 },
  async () => {
    const { takeIn, serve } = await newShop();
    const { parcel, number, core } = await takeIn({ pay: "500" });
    await core.sync();
    await step("work");
    await onPage(parcel, "POST", "/payment/said-paid");
    const app = await serve(number);
    await app.press("Next: they pay the seller");
    await app.see("The seller has not confirmed yet");
    expect(app.text()).not.toContain("55501");
    const { version } = await as<{ version: number }>(
      "seller",
      "GET",
      `/pay-on-delivery/${parcel}`,
    );
    await as("seller", "POST", `/pay-on-delivery/${parcel}/dispute`, { version });
    await app.press("Look for the answer again");
    await app.see("The seller has not seen the money");
    expect((await now(parcel)).status).not.toBe("DELIVERED");
    expect(await setAside()).toEqual([]);
  },
);

test(
  "a rider comes in vain, comes again and gives the parcel to its buyer with the code",
  { timeout: 110_000 },
  async () => {
    const { world, environment, pass, takeOne, atTheDoor } = await newRider();
    const { parcel, number } = await takeOne();
    let app = await atTheDoor();
    await pass(9);
    await app.press("Record: nobody answered");
    await app.press("Save it");
    await vi.waitFor(async () => expect(await seen(parcel)).toHaveLength(1), { timeout: 20_000 });
    cleanup();
    expect(await step("tries", { parcel })).toEqual({ tries: [1, 0] });
    const { missed } = await onPage<{ missed: { reason: string } | null }>(
      parcel,
      "GET",
      "/parcel",
    );
    expect(missed?.reason).toBe("NOT_ANSWERING");

    await pass(20 * 60);
    const code = digitsIn(await textAbout(parcel, /\b\d{6}\b/));
    app = onScreen(world, environment);
    await app.pressTab("Holding");
    await app.press(/\d{4} \d{4} \d{5}/);
    await app.press("I am at the door");
    await app.press("Scan the parcel");
    await app.show(number);
    await app.press(/types the digits$/);
    await typeProof(app, code);
    await app.press(/has it$/);
    await isDelivered(parcel);
    const { steps: story } = await onPage<{ steps: readonly { kind: string }[] }>(
      parcel,
      "GET",
      "/parcel",
    );
    expect(story.map(({ kind }) => kind).slice(0, 2)).toEqual(["HANDED_OVER", "TRIED"]);
    expect(await setAside()).toEqual([]);
  },
);

test(
  "a parcel that nobody wants goes from the shop over a rider back to its seller",
  { timeout: 110_000 },
  async () => {
    const rider = await newRider();
    const shop = await newShop();
    const { parcel, number, core } = await shop.takeIn();
    await core.sync();
    await textAbout(parcel, /\b\d{6}\b/);
    let app = await shop.serve(number);
    await app.press("Not what they ordered");
    await app.choose("It is not what I ordered");
    await app.press("Next");
    await app.see("It goes back to the seller");
    await vi.waitFor(async () => expect((await now(parcel)).status).toBe("EXPIRED"), {
      timeout: 20_000,
    });
    cleanup();
    await textAbout(parcel, /refused parcel/);
    const { ms: nowMs } = await step<{ ms: number }>("now");
    const untilMs = Date.parse((await now(parcel)).buyer_may_object_until ?? "");
    await shop.pass(Math.ceil((untilMs - nowMs) / MINUTE) + 15);
    await rider.sameTime();
    await step("work");
    await step("assign", { parcel });

    app = onScreen(shop.world, shop.environment);
    await app.press(/^Duka la Kona owner.*since/);
    await app.pressTab("Riders");
    await app.press(/^Asha/);
    await app.press("Show the square for 1 parcel");
    const square = squareOn("They scan this square");
    cleanup();
    app = onScreen(rider.world, rider.environment);
    await app.press("Scan a parcel");
    await app.show(square);
    await app.see("From Duka la Kona");
    await app.show(number);
    await app.press("I have this parcel");
    await vi.waitFor(
      async () => {
        const last = (await now(parcel)).handoffs.at(-1);
        expect([last?.from_party.kind, last?.to_party.kind]).toEqual(["LOCATION", "RIDER"]);
      },
      { timeout: 20_000 },
    );
    await app.see("On record they are with you now");
    cleanup();

    const code = digitsIn(await textAbout(parcel, /\b\d{6}\b/, "seller"));
    app = onScreen(rider.world, rider.environment);
    await app.press("Scan a parcel");
    await app.show(number);
    await app.press("Give it back to the seller");
    await app.type(code);
    await app.press("Check");
    await vi.waitFor(async () => expect((await now(parcel)).status).toBe("RETURNED"), {
      timeout: 20_000,
    });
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
