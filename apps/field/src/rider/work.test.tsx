// @vitest-environment happy-dom
import { afterEach, expect, test, vi } from "vitest";

import { cleanup, onScreen } from "../../preview/onScreen";
import { CODE, sampleWorld, type World } from "../../preview/sample/world";
import { at, brian, NOW, peter, sampleServer } from "../../preview/sample/work";
import { MemoryKeyStore } from "../offline/testing/fakes";
import { REGISTRATION, TestPhone } from "../offline/testing/phone";
import { says } from "../offline/testing/says";
import { notYetAvailable } from "../work/notYetAvailable";
import { answered } from "../work/answer";

vi.mock("@noble/curves/ed25519.js", () => import("../offline/testing/nativeEd25519"));
afterEach(cleanup);

const MINUTE = 60_000;
const eventsOf = async ({ device }: World, kind: string) =>
  (await device.provenEvents()).filter((event) => event.kind === kind);

async function atTheSeller(world: World) {
  const app = onScreen(world);
  await app.press("Scan a parcel");
  await app.show("4821709364412");
  await app.see("About as big as what?");
  return app;
}

async function measuring(world: World) {
  const app = await atTheSeller(world);
  await app.press("Not sure: measure");
  await app.write("Long", "31");
  await app.write("Wide", "24");
  await app.write("High", "9");
  return app;
}

test("a glance at the size, one yes and the seller's code are enough", async () => {
  const world = await sampleWorld();
  const app = await atTheSeller(world);
  const yes = "Yes: the seller’s code";
  expect((await app.button(yes)).getAttribute("aria-disabled")).toBe("true");
  await app.choose("A shoe box");
  await app.press(yes);
  await app.see("Turn the phone to the seller");
  await app.type("000000");
  await app.press("Check");
  await app.see("Tries left: 4");
  await app.type(CODE);
  await app.press("Check");
  await app.see("From now on you answer for this parcel.");
  expect(await eventsOf(world, "COLLECT")).toHaveLength(1);
  await app.press("Done here");
  await app.pressTab("Holding");
  await app.see("3 parcels with you");
});

test("a parcel that looks bigger than booked is measured before anything else", async () => {
  const app = await atTheSeller(await sampleWorld());
  await app.choose("A soda crate");
  await app.see("It looks bigger than booked");
  expect(app.text()).not.toContain("Yes: the seller’s code");
  await app.press("Measure it");
  await app.see("Measure it first");
});

test("a parcel that is too heavy stays with the seller, and nothing is recorded", async () => {
  const world = await sampleWorld();
  const app = await measuring(world);
  await app.write("Weight in kg", "7,2");
  await app.press("Check it");
  await app.see("Do not take it yet");
  expect(app.text()).not.toContain("Yes: the seller’s code");
  await app.press("Leave it with the seller");
  expect(await eventsOf(world, "COLLECT")).toHaveLength(0);
});

test("without a scale the weight is left empty, never guessed", async () => {
  const app = await measuring(await sampleWorld());
  await app.press("I have no scale");
  await app.press("Check it");
  await app.see("Not weighed");
});

test("a parcel that is on no list here is not taken and not delivered", async () => {
  const world = await sampleWorld();
  const app = onScreen(world);
  await app.press("Scan a parcel");
  await app.show("4818207193600");
  await app.see("Not on this phone’s list");
  await app.press("Yes, it was in my bag");
  await app.see("Do not deliver it.");
  await app.see("This is not on record yet");
});

test("a label that is not ours is said once, and the same label in view counts once", async () => {
  const world = await sampleWorld();
  const app = onScreen(world);
  await app.press("Scan a parcel");
  await app.show("https://evil.example/4821709364412");
  await app.show("https://evil.example/4821709364412");
  await app.see("That is not one of our labels");
  expect(world.phone.felt).toEqual(["WRONG"]);
});

test("a camera that is refused, and refused for good, leaves typing the number", async () => {
  const world = await sampleWorld();
  world.phone.cameraPermission = "ASK";
  world.phone.answer = "BLOCKED";
  const app = onScreen(world);
  await app.press("Scan a parcel");
  await app.press("Use the camera");
  await app.see("The app may not use the camera");
  await app.press("Open the settings");
  expect(world.phone.opened).toEqual(["app settings"]);
  await app.press("Type the number");
  await app.type("4821703964412");
  await app.see("This number cannot be right");
  await app.press("Clear");
  await app.type("4821709364412");
  await app.press("Find it");
  await app.see("About as big as what?");
});

test("the camera is allowed in the settings and the rider comes back", async () => {
  const world = await sampleWorld();
  world.phone.cameraPermission = "BLOCKED";
  const app = onScreen(world);
  await app.press("Scan a parcel");
  await app.see("The app may not use the camera");
  world.phone.cameraPermission = "ALLOWED";
  world.phone.comeToFront();
  await app.see("Point at the label");
});

const NEWER = { accepts: ["ATTEMPT_FAILED.visit"] };

async function nobodyAt(world: World) {
  const app = onScreen(world);
  await app.pressTab("Holding");
  await app.press(/4820 5528 31074/);
  await app.press("I am at the door");
  await app.press("Nobody here");
  await app.see("of 8 minutes");
  return app;
}

test("nobody answered opens after the wait alone, asks for no call, and is written once", async () => {
  const world = await sampleWorld();
  const app = await nobodyAt(world);
  await app.see("This app cannot give you a number for Peter yet.");
  expect(app.text()).not.toMatch(/Record: nobody answered|Calls:|Call Peter/);
  world.phone.elapsed = 9 * MINUTE;
  await app.press("Record: nobody answered");
  await app.see("It counts as one try.");
  expect(app.text()).not.toMatch(/does not count/i);
  await app.press("Save it");
  await app.see("You still have it");
  const [event] = await eventsOf(world, "ATTEMPT_FAILED");
  expect(event?.payload).toMatchObject({ parcel_id: "p-peter", reason: "NOT_ANSWERING" });
  expect(await eventsOf(world, "ATTEMPT_FAILED")).toHaveLength(1);
  expect(world.phone.opened).toEqual([]);
});

test("a rider who is given a number to call is asked for three calls, and it is dialled as it is", async () => {
  const server = sampleServer(() => NOW);
  const numberFor = async () => answered("0800 000 111", NOW);
  const world = await sampleWorld({ server: { ...server, calls: { numberFor } } });
  const app = await nobodyAt(world);
  world.phone.elapsed = 9 * MINUTE;
  await app.see("Calls: 0 of 3");
  expect(app.text()).not.toContain("Record: nobody answered");
  for (let n = 0; n < 3; n += 1) await app.press("Call Peter");
  expect(world.phone.opened).toEqual(Array(3).fill("dial 0800 000 111"));
  await app.see("The app sees that you opened the dialler.");
  await app.press("Record: nobody answered");
});

test("the wait goes on after the app was killed, from the time of arrival", async () => {
  const world = await sampleWorld();
  await nobodyAt(world);
  world.device.clock.now = NOW + 6 * MINUTE;
  const again = onScreen(world, world.restarted());
  await again.press(/You are at a stop/);
  await again.press("Nobody here");
  await again.see("6 min 00 s");
});

test("not safe is one press, is written at once and asks nothing", async () => {
  const world = await sampleWorld();
  const app = await nobodyAt(world);
  await app.press("Not safe: leave now");
  await app.see("It is saved: “not safe”");
  const [event] = await eventsOf(world, "ATTEMPT_FAILED");
  expect(event?.payload["reason"]).toBe("UNSAFE");
  await app.press("Call for help: 999");
  expect(world.phone.opened).toEqual(["dial 999"]);
});

test("not safe on a full phone still says leave now, and does not claim to be saved", async () => {
  const world = await sampleWorld();
  const app = await nobodyAt(world);
  await app.settle();
  world.device.disk.capacity = 1;
  await app.press("Not safe: leave now");
  await app.see("Leave now");
  await app.see("Not saved yet. Leave first");
  expect(app.text()).not.toContain("It is saved");
});

test("leaving early because of rain writes nothing untrue, and stays on this phone with its reason", async () => {
  const world = await sampleWorld();
  const app = await nobodyAt(world);
  await app.press("I must leave");
  await app.see("nothing is sent and it is not a try");
  await app.choose("It is raining hard");
  await app.press("Save and leave");
  await app.see("You left early. It is kept on this phone");
  expect(app.text()).not.toMatch(/nobody answered/i);
  await app.press("Next job");
  await app.pressTab("Holding");
  await app.see("Left early: It is raining hard");
  expect(await eventsOf(world, "ATTEMPT_FAILED")).toHaveLength(0);
});

test("a server that can read whole stops hears why the rider left early, and the rider is told so", async () => {
  const world = await sampleWorld(NEWER);
  const app = await nobodyAt(world);
  world.phone.elapsed = 3 * MINUTE + 0.4;
  await app.press("I must leave");
  await app.see("It is not a try for the buyer");
  await app.choose("It is raining hard");
  await app.press("Save and leave");
  await app.see("It is on record as you said it.");
  expect(app.text()).not.toMatch(/kept on this phone|office does not know/i);
  const [event] = await eventsOf(world, "ATTEMPT_FAILED");
  expect(event?.payload).toMatchObject({
    parcel_id: "p-peter",
    reason: "LEFT_EARLY",
    visit: { waited_ms: 3 * MINUTE, has_number: false, calls: [], left_because: "RAIN" },
  });
});

test("nobody answered carries the whole stop to a server that can read it", async () => {
  const server = sampleServer(() => NOW);
  const numberFor = async () => answered("0800 000 111", NOW);
  const world = await sampleWorld({ ...NEWER, server: { ...server, calls: { numberFor } } });
  const app = await nobodyAt(world);
  world.phone.elapsed = 9 * MINUTE;
  for (let n = 0; n < 3; n += 1) await app.press("Call Peter");
  await app.press("Record: nobody answered");
  await app.press("Save it");
  await app.see("You still have it");
  const [event] = await eventsOf(world, "ATTEMPT_FAILED");
  expect(event?.payload).toMatchObject({
    reason: "NOT_ANSWERING",
    visit: { arrived_at_ms: NOW, waited_ms: 9 * MINUTE, has_number: true, left_because: null },
  });
  const { calls } = event?.payload["visit"] as unknown as { calls: readonly object[] };
  expect(calls).toHaveLength(3);
});

test("a phone that was told nothing, or nonsense, writes the older form", async () => {
  for (const accepts of [undefined, "ATTEMPT_FAILED.visit", [7], ["SOMETHING.else"]]) {
    const world = await sampleWorld({ accepts });
    const app = await nobodyAt(world);
    await app.press("Not safe: leave now");
    await app.see("It is saved: “not safe”");
    const [event] = await eventsOf(world, "ATTEMPT_FAILED");
    expect(event?.payload).toEqual({
      parcel_id: "p-peter",
      leg_id: expect.anything(),
      reason: "UNSAFE",
    });
    cleanup();
  }
});

test("leaving early on a full phone says that it is not saved, and nothing pretends", async () => {
  const world = await sampleWorld();
  const app = await nobodyAt(world);
  await app.press("I must leave");
  await app.choose("Something else");
  await app.settle();
  world.device.disk.capacity = 1;
  await app.press("Save and leave");
  await app.see("Not saved");
  expect(app.text()).not.toContain("You left early");
});

test("a shift starts and ends by the rider's own press, and never reads a position", async () => {
  const world = await sampleWorld({ server: notYetAvailable });
  const app = onScreen(world);
  await app.pressTab("More");
  await app.press("My shift");
  await app.press("Start my shift");
  await app.see("You are on shift");
  await app.see("Never between two stops.");
  await app.press("Take a break");
  await app.see("You are on a break");
  await app.press("Go on");
  await app.press("End my shift");
  await app.see("You still answer for 2 parcels");
  expect((await app.button("End my shift")).getAttribute("aria-disabled")).toBe("true");
  for (let n = 0; n < 2; n += 1) {
    await app.press("It stays with me tonight");
    await app.press("Yes, it stays with me");
  }
  await app.press("End my shift");
  await app.see("The day is closed on this phone");
  expect([world.phone.watching, world.phone.reads]).toEqual([0, 0]);
});

test("a position is looked for from opening a stop until it is done, and never between two", async () => {
  const world = await sampleWorld();
  const app = onScreen(world);
  const { phone } = world;
  await app.pressTab("Holding");
  await app.press(/4820 5528 31074/);
  expect([phone.watching, phone.reads]).toEqual([1, 0]);
  await app.press("I am at the door");
  await app.see("Ask for Peter Kiprono");
  expect([phone.watching, phone.reads]).toEqual([1, 1]);
  await app.press("Scan the parcel");
  await app.show("4820552831074");
  await app.press("Peter types the digits");
  await app.type("4471");
  await app.press("Next");
  await app.type(CODE);
  await app.press("Check");
  await app.press("Peter has it");
  await app.see("Handed over");
  expect([phone.watching, phone.reads]).toEqual([0, 2]);
  await app.press("Next job");
  await app.pressTab("Jobs");
  await app.pressTab("Holding");
  expect([phone.watching, phone.reads]).toEqual([0, 2]);
});

test("not safe tells a person before the queue moves, sends what waits, and says who knows", async () => {
  const alarms: string[] = [];
  const server = sampleServer(() => NOW);
  const alarm = async (kind: string) => (alarms.push(kind), answered(true as const, NOW));
  const world = await sampleWorld({ server: { ...server, tell: { ...server.tell, alarm } } });
  const app = await nobodyAt(world);
  await app.press("Not safe: leave now");
  await app.see("Our office has been told");
  expect(alarms).toEqual(["UNSAFE"]);
});

test("with a server that cannot raise an alarm, nobody is said to know", async () => {
  const world = await sampleWorld({ server: notYetAvailable });
  const app = onScreen(world);
  await app.press("Help");
  await app.press("I was robbed, or I am followed");
  await app.see("Nobody has been told yet");
  expect(app.text()).not.toContain("has been told,");
});

test("robbed with no network: nobody knows, and it is told as soon as there is one", async () => {
  const alarms: string[] = [];
  const server = sampleServer(() => NOW);
  const alarm = async (kind: string) => (alarms.push(kind), answered(true as const, NOW));
  const world = await sampleWorld({ server: { ...server, tell: { ...server.tell, alarm } } });
  world.phone.setOnline(false);
  const app = onScreen(world);
  await app.press("Help");
  await app.press("I was robbed, or I am followed");
  await app.see("There is no network. We try again by ourselves");
  expect(alarms).toEqual([]);
  world.phone.setOnline(true);
  await app.see("Our office has been told");
  expect(alarms).toEqual(["ROBBED"]);
});

test("a rider who refuses the position starts the shift, and nothing follows them", async () => {
  const world = await sampleWorld({ server: notYetAvailable });
  world.phone.positionPermission = "BLOCKED";
  const app = onScreen(world);
  await app.pressTab("More");
  await app.press("My shift");
  await app.see("Position not recorded");
  await app.press("Start my shift");
  await app.see("You are on shift");
});

test("signing out is not possible while a record is only on this phone", async () => {
  const world = await sampleWorld();
  world.phone.setOnline(false);
  const app = await nobodyAt(world);
  await app.press("Not safe: leave now");
  await app.press("I am in a safe place");
  await app.pressTab("More");
  await app.press("Settings and help");
  await app.press("Sign out");
  await app.see("You cannot sign out yet");
  expect(app.text()).not.toContain("Sign out anyway");
  world.phone.setOnline(true);
  await app.see("Sign out anyway");
  await app.press("Sign out anyway");
  await app.see("Your phone number");
  expect(world.device.keys.values.has("session.rider-1")).toBe(false);
});

test("a nearly empty battery shows the list to write down, once, and not in the middle of a job", async () => {
  const world = await sampleWorld();
  world.phone.charge = { percent: 7, isCharging: false };
  const app = onScreen(world);
  await app.see("Battery 7%");
  await app.see("55237");
  await app.see("31074");
  await app.press("I have written them down");
  await app.see("parcels with you");
  world.phone.charge = { percent: 7, isCharging: true };
  await onScreen(world, world.restarted()).see("Next");
});

test("a clock that is ahead is said on every page, with fix it first", async () => {
  const world = await sampleWorld();
  world.sync.timeMs = NOW - 3 * 60 * MINUTE;
  const app = await nobodyAt(world);
  await app.press("Not safe: leave now");
  await app.press("I am in a safe place");
  await app.see("Clock is wrong.");
  await app.press(/Clock is wrong/);
  await app.press(/Fix it before the next parcel/);
  await app.see("We cannot accept a time that has not come yet.");
  await app.press("Open the settings");
  expect(world.phone.opened).toEqual(["clock settings"]);
});

test("a server that knows more than this phone stops it, and help still works", async () => {
  const world = await sampleWorld();
  const { exchange } = world.sync;
  world.sync.exchange = async (batch) => {
    const answer = await exchange.call(world.sync, batch);
    return { ...answer, body: { ...(answer.body as object), acknowledged_through: 99 } };
  };
  const app = await nobodyAt(world);
  await app.press("Not safe: leave now");
  await app.see("Stop working with this phone");
  await app.see("1111 1111");
  await app.press("Help");
  await app.see("You first. Parcels later.");
});

test("with a server that has no job list the app says so, makes nothing up and still works", async () => {
  const world = await sampleWorld({ server: notYetAvailable });
  const app = onScreen(world);
  await app.see("Not available yet");
  await app.see("Our system cannot send your jobs to this app yet.");
  for (const made of ["Brian", "Peter", "Thika", "KES"]) expect(app.text()).not.toContain(made);
  await app.press("Notifications, 0 new");
  await app.see("Our system cannot send notifications to this app yet.");
  await app.back();
  await app.pressTab("Holding");
  await app.see("2 parcels with you");
});

test("the phone's back button does what the arrow does, and leaves the app only from Today", async () => {
  const app = onScreen(await sampleWorld());
  await app.see("parcels with you");
  expect(await app.back()).toBe(false);
  await app.pressTab("More");
  await app.press("Settings and help");
  expect(await app.back()).toBe(true);
  await app.see("My record");
  expect(await app.back()).toBe(true);
  await app.see("Scan a parcel");
});

test("the language changes at once and is kept", async () => {
  const world = await sampleWorld();
  const app = onScreen(world);
  await app.pressTab("More");
  await app.press("Settings and help");
  await app.pressTab("Kiswahili");
  await app.see("Mipangilio na msaada");
  await onScreen(world, world.restarted()).see("Skani kifurushi");
});

test("an offer whose answer never came is neither yours nor lost", async () => {
  const server = sampleServer(() => NOW);
  const world = await sampleWorld({
    server: { ...server, jobs: { ...server.jobs, accept: async () => ({ state: "UNKNOWN" }) } },
  });
  const app = onScreen(world);
  await app.pressTab("Jobs");
  await app.pressTab(/Offers/);
  await app.press(/KES 180/);
  await app.press("Take this job");
  await app.see("We do not know yet if it is yours");
  await app.see("Do not ride there yet.");
});

test("a job that was cancelled says who holds the parcel and where it goes", async () => {
  const server = sampleServer(() => NOW);
  const cancelled = {
    ...brian,
    change: { kind: "CANCELLED", atMs: at(13, 40), takeTo: "Thika hub" },
  } as const;
  const work = async () => answered({ jobs: [cancelled, peter], offers: [], blocked: null }, NOW);
  const world = await sampleWorld({ server: { ...server, jobs: { ...server.jobs, work } } });
  const app = onScreen(world);
  await app.press("Open this job");
  await app.see("Do not deliver this");
  await app.see("Thika hub");
  expect(app.text()).not.toContain("I have arrived");
});

test("a new phone: sign in, pair, read what is recorded, and work", async () => {
  const world = await sampleWorld({ server: notYetAvailable });
  const device = new TestPhone();
  device.clock.now = NOW;
  const answers: Record<string, () => Response> = {
    "/sign-in/code-requests": () =>
      says("POST /sign-in/code-requests", { valid_for_seconds: 300 }, { status: 202 }),
    "/sign-in/code": () =>
      says("POST /sign-in/code", {
        sign_in_id: "s",
        token: "t",
        expires_at: "2027-02-01T00:00:00Z",
      }),
    "/session": () =>
      says("GET /session", {
        person: { id: "rider-1", full_name: "Kevin Otieno" },
        active_organisation_id: null,
        organisations: [],
      }),
    "/devices": () => says("POST /devices", REGISTRATION, { status: 201 }),
  };
  const environment = {
    ...world.environment,
    keys: device.keys,
    signingKeys: device.signingKeys,
    marker: device.marker,
    openStore: async () => ({ state: "OPEN", store: device.store }) as const,
    clock: device.clock,
    random: device.random,
    fetch: async (url: RequestInfo | URL) =>
      answers[new URL(String(url)).pathname]?.() ?? new Response("{}", { status: 404 }),
  };
  world.phone.positionPermission = "ASK";
  world.phone.answer = "BLOCKED";
  const app = onScreen(world, environment);
  await app.write("Your phone number", "0700 000 471");
  await app.press("Send me a code");
  await app.see("If the number ending 471 may use this app");
  expect(app.text()).not.toContain("0700 000 471");
  await app.type("123456");
  await app.press("Check");
  await app.see("Make this your work phone");
  await app.press("Use this phone");
  await app.see("What we record about you");
  await app.press("Next");
  await app.press("I have read this");
  await app.see("May we use your position at a stop?");
  await app.press("Ask me now");
  await app.see("You are holding nothing");
  const again = onScreen(world, environment);
  await again.see("You are holding nothing");
});

test("a phone that lost its key says so, pairs again, and keeps both the bag and the old records", async () => {
  const world = await sampleWorld();
  const { device } = world;
  world.phone.setOnline(false);
  const before = onScreen(world);
  await before.pressTab("Holding");
  await before.press(/4820 5528 31074/);
  await before.press("I am at the door");
  await before.press("Not safe");
  await before.see("It is saved: “not safe”");
  await before.settle();
  const waiting = (await device.provenEvents()).filter(({ kind }) => kind === "ATTEMPT_FAILED");
  expect(waiting).toHaveLength(1);
  cleanup();
  device.keys.values.delete("signing_seed");
  world.phone.setOnline(true);
  const environment = {
    ...world.restarted(),
    fetch: async (url: RequestInfo | URL) =>
      new URL(String(url)).pathname === "/devices"
        ? says("POST /devices", {
            ...REGISTRATION,
            deviceId: "22222222-2222-4222-8222-222222222222",
          })
        : new Response("{}", { status: 404 }),
  };
  world.sync.events.clear();
  const app = onScreen(world, environment);
  await app.see("This phone lost its security key");
  await app.see("1 record is not sent yet");
  await app.press("Pair this phone");
  await app.press(/Use this phone|Pair/);
  await app.see("2parcels with you");
  await app.see("1 older record is still here");
  await app.press(/1 older record is still here/);
  await app.see("Our system cannot take them yet. They stay safe here.");
});

test("a second person cannot work on a phone that signs for someone else", async () => {
  const world = await sampleWorld();
  const other = {
    id: "rider-2",
    name: "Someone Else",
    worksFor: null,
    role: "RIDER",
    ending: "002",
  };
  await world.device.keys.write("person", JSON.stringify(other));
  const app = onScreen(world);
  await app.see("This is someone else’s work phone");
});

test("secure storage that does not answer never leads to pairing", async () => {
  const world = await sampleWorld();
  const keys = new MemoryKeyStore();
  keys.read = async () => {
    throw new Error("busy");
  };
  const app = onScreen(world, { ...world.environment, keys });
  await app.see("The phone did not answer");
  expect(app.text()).not.toMatch(/work phone|Sign in/);
});

test("a build without a server it may use says so and does nothing else", async () => {
  const world = await sampleWorld();
  await onScreen(world, { ...world.environment, address: null }).see("This build is not set up");
});

test("a full phone cannot start or end a shift, says so, and nothing follows the rider", async () => {
  const world = await sampleWorld({ server: notYetAvailable });
  const app = onScreen(world);
  await app.pressTab("More");
  await app.press("My shift");
  await app.settle();
  const { capacity } = world.device.disk;
  world.device.disk.capacity = 1;
  await app.press("Start my shift");
  await app.see("Nothing was saved.");
  world.device.disk.capacity = capacity;
  await app.press("Try again");
  await app.see("You are on shift");
});
