import { expect, test } from "vitest";

import { signerFrom, verifierOf } from "../offline/crypto";
import { beginPairing, completePairing } from "../offline/pairing";
import { FakeClock, InstantTimer, MemoryKeyStore } from "../offline/testing/fakes";
import { DEVICE_ID, REGISTRATION, TestPhone, transfer } from "../offline/testing/phone";
import { isRequestSignedBy } from "../offline/wire/deviceRequest";
import { says } from "../offline/testing/says";
import { AppRecords } from "../work/appRecords";
import { serverAddress } from "./address";
import { ApiClient } from "./apiClient";
import { fetchCodes } from "./fetchCodes";
import { handInLeft } from "./handInLeft";
import { pairPhone } from "./pairPhone";
import { readPlace } from "./places";
import { Session } from "./session";

const PATIENCE = 20_000;
const NEW_DEVICE = { ...REGISTRATION, deviceId: "22222222-2222-4222-8222-222222222222" };

type Handler = (url: string, init: RequestInit) => Response | Promise<Response>;

function setUp(handler: Handler, patience: "waits" | "ends" = "waits") {
  const calls: { url: string; init: RequestInit }[] = [];
  const keys = new MemoryKeyStore();
  const clock = new FakeClock();
  const api = new ApiClient({
    address: "https://api.test",
    timer: new InstantTimer(patience === "waits" ? new Set([PATIENCE]) : new Set()),
    token: () => Session.tokenIn(keys, clock),
    fetch: async (input, init = {}) => {
      calls.push({ url: String(input), init });
      return handler(String(input), init);
    },
  });
  return { api, calls, keys, clock, session: new Session(api, keys, clock) };
}

const problem = (status: number, code: string, headers = {}) =>
  Response.json({ error: { code, message: "m", reference: "E9TR 4K7M" } }, { status, headers });

const signedIn: Handler = (url) =>
  url.endsWith("/sign-in/code")
    ? says("POST /sign-in/code", {
        sign_in_id: "s",
        token: "secret",
        expires_at: "2027-02-01T00:00:00Z",
      })
    : says("GET /session", {
        person: { id: "rider-1", full_name: "Kevin Otieno", phone: "+254700000471" },
        active_organisation_id: "o",
        organisations: [{ id: "o", name: "Mwendo Carriers", roles: ["rider"] }],
      });

test.each([
  ["https://api.example.co.ke", false, "https://api.example.co.ke"],
  ["https://api.example.co.ke/", false, "https://api.example.co.ke"],
  ["http://localhost:8000", true, "http://localhost:8000"],
  ["http://localhost:8000", false, null],
  ["http://api.example.co.ke", true, null],
  ["http://localhost.evil.test", true, null],
  ["https://user@evil.test", true, null],
  [undefined, true, null],
])("the address %s in development %s is %s", (configured, isDevelopment, expected) => {
  expect(serverAddress(configured, isDevelopment)).toBe(expected);
});

test("signing in keeps the token in secure storage only, and never the phone number", async () => {
  const { session, keys, calls } = setUp(signedIn);
  expect(await session.signIn("0700 000 471", "123456", "k")).toBe("DONE");
  const rider = {
    id: "rider-1",
    name: "Kevin Otieno",
    worksFor: "Mwendo Carriers",
    role: "RIDER",
    ending: "471",
  };
  expect(await session.person()).toEqual(rider);
  expect(calls[1]?.init.headers).toMatchObject({ Authorization: "Bearer secret" });
  const kept = [...keys.values.values()].join(" ");
  expect(kept).toContain("secret");
  expect(kept).not.toMatch(/700000471|123456/);
});

test("an ended session is not sent, and the rider is still known", async () => {
  const { session, keys, clock } = setUp(signedIn);
  await session.signIn("0700000471", "123456", "k");
  clock.now = Date.parse("2027-02-02T00:00:00Z");
  expect(await Session.tokenIn(keys, clock)).toBeNull();
  expect((await session.person())?.name).toBe("Kevin Otieno");
});

const reference = "E9TR 4K7M";
test.each([
  [problem(401, "unauthenticated"), { kind: "NOT_RIGHT", untilMs: null }],
  [
    problem(429, "too_many_requests", { "retry-after": "60" }),
    { kind: "WAIT", untilMs: new FakeClock().now + 60_000, reference },
  ],
  [problem(500, "error"), { kind: "BROKEN", reference }],
  [problem(422, "invalid_phone"), { kind: "BAD_PHONE" }],
])("a refused sign-in says only what the server said", async (response, expected) => {
  const { session } = setUp(() => response);
  expect(await session.signIn("0700000471", "123456", "k")).toEqual(expected);
});

test("a number that cannot be one is not sent", async () => {
  const { session, calls } = setUp(signedIn);
  expect(await session.requestCode("12345", "k")).toEqual({ kind: "BAD_PHONE" });
  expect(calls).toHaveLength(0);
});

test("a server that never answers is given up once, and not asked again", async () => {
  const { session, calls } = setUp(() => new Promise<Response>(() => undefined), "ends");
  expect(await session.requestCode("0700000471", "k")).toEqual({ kind: "NO_NETWORK" });
  expect(calls).toHaveLength(1);
});

test("signing out forgets the session also when the server cannot be told", async () => {
  const { session, keys } = setUp(() => Promise.reject(new TypeError("network")));
  keys.values.set("session.rider-1", JSON.stringify({ token: "t", expiresAtMs: 9e15 }));
  keys.values.set("person", JSON.stringify({ id: "rider-1" }));
  await session.signOut("k");
  expect([...keys.values.keys()]).toEqual([]);
});

test.each([
  ["00:00", 1_440],
  ["20:00", 1_200],
])("a shop that closes at %s is open until then", async (closes, minute) => {
  const counts = { max_parcels: null, occupied: 0, reserved: 0, evidence: 0 };
  const weekly = [{ weekday: 0, hours: { opens: "08:00", closes } }];
  const { api } = setUp((url) =>
    url.endsWith("/occupancy")
      ? says("GET /locations/{locationId}/occupancy", { status: "active", ...counts })
      : says("GET /locations/{locationId}/opening-hours", { schedule: { weekly, exceptions: [] } }),
  );
  const place = await readPlace(api, "shop-1", 0);
  if (place.state !== "OK") throw new Error(place.state);
  expect(place.value.week[0]).toEqual({ opens: 480, closes: minute });
  expect(place.value.week[1]).toBeNull();
});

const FACTS = { appVersion: "1.0.0", model: "Tecno" };

test("pairing is signed by the new key over the bytes that are sent", async () => {
  const phone = new TestPhone();
  const { api, calls } = setUp(() => says("POST /devices", REGISTRATION, { status: 201 }));
  expect(await pairPhone(phone.parts, api, FACTS, "k")).toEqual({ state: "PAIRED" });
  const { body, headers } = calls[0]?.init ?? {};
  const bytes = body as unknown as Uint8Array;
  const { key } = JSON.parse(new TextDecoder().decode(bytes)) as {
    key: { alg: "ed25519"; publicKey: string };
  };
  const signature = (headers as Record<string, string>)["Device-Signature"] ?? "";
  expect(isRequestSignedBy("pair", bytes, signature, verifierOf(key))).toBe(true);
  expect((await phone.start()).state).toBe("READY");
});

test("a lost answer to pairing is asked again with the same key and body", async () => {
  const phone = new TestPhone();
  const answers = [new TypeError("network"), says("POST /devices", REGISTRATION)];
  const { api, calls } = setUp(() => {
    const next = answers.shift();
    if (next instanceof Response) return next;
    throw next;
  });
  expect(await pairPhone(phone.parts, api, FACTS, "k")).toEqual({ state: "NO_NETWORK" });
  expect((await phone.start()).state).toBe("NOT_PAIRED");
  expect(await pairPhone(phone.parts, api, FACTS, "k")).toEqual({ state: "PAIRED" });
  expect(calls[0]?.init.body).toEqual(calls[1]?.init.body);
});

test("a full phone is never told that it is paired", async () => {
  const phone = new TestPhone();
  phone.disk.capacity = 10;
  const { api } = setUp(() => says("POST /devices", REGISTRATION));
  expect(await pairPhone(phone.parts, api, FACTS, "k")).toEqual({ state: "NOT_SAVED" });
});

async function codesFrom(answer: (heldThrough: number) => Response) {
  const phone = await TestPhone.paired();
  const core = await phone.open();
  const key = await phone.signingKeys.find();
  if (key === null) throw new Error("no key");
  const asked: number[] = [];
  const { api, calls } = setUp((_, init) => {
    const text = new TextDecoder().decode(init.body as Uint8Array<ArrayBuffer>);
    const { held_through: heldThrough } = JSON.parse(text) as { held_through: number };
    asked.push(heldThrough);
    return answer(heldThrough);
  });
  const records = new AppRecords(phone.store);
  const fetch = () =>
    fetchCodes({ api, deviceId: DEVICE_ID, signer: signerFrom(key), grants: core.grants, records });
  return { phone, core, calls, asked, records, fetch };
}

test("codes are fetched until nothing comes, and each message is confirmed by its number", async () => {
  const batches: Record<string, unknown>[] = [];
  const parcels = [{ parcel_id: "parcel-1", tracking_number: "4821664055237" }];
  const { phone, core, calls, asked, records, fetch } = await codesFrom((held) =>
    says("POST /device-grants", held === 0 ? { batches, parcels } : { batches: [], parcels: [] }),
  );
  batches.push({ ...(await phone.grantBatch([await phone.grant()])) });
  expect(await fetch()).toBe("UP_TO_DATE");
  expect(asked).toEqual([0, 1]);
  expect(calls[0]?.init.headers).not.toHaveProperty("Authorization");
  expect(await core.grants.armed()).toHaveLength(1);
  expect(await records.all("app_parcels")).toEqual([
    { parcelId: "parcel-1", trackingNumber: "4821664055237" },
  ]);
});

test("a server that cannot send codes yet is a state of its own", async () => {
  const { fetch, asked } = await codesFrom(() => problem(404, "not_found"));
  expect(await fetch()).toBe("NOT_AVAILABLE");
  expect(asked).toHaveLength(1);
});

test("a server that sends the same message for ever is asked once more and then left", async () => {
  const batches: Record<string, unknown>[] = [];
  const { phone, fetch, asked } = await codesFrom(() =>
    says("POST /device-grants", { batches, parcels: [] }),
  );
  batches.push({ ...(await phone.grantBatch([])) });
  expect(await fetch()).toBe("REFUSED");
  expect(asked).toEqual([0, 1]);
});

async function handedIn(answer: (sent: Record<string, unknown>) => Response) {
  const phone = await TestPhone.paired();
  const core = await phone.open();
  for (const name of ["a", "b"]) await core.record(transfer(name));
  await phone.disk.idle();
  phone.keys.values.clear();
  await beginPairing(phone.parts);
  await completePairing(phone.parts, NEW_DEVICE);
  const { left } = await phone.open();
  const key = await phone.signingKeys.find();
  if (key === null) throw new Error("the new key is there");
  const { api, calls } = setUp((_, { body }) =>
    answer(JSON.parse(new TextDecoder().decode(body as Uint8Array)) as Record<string, unknown>),
  );
  const { deviceId } = NEW_DEVICE;
  const signer = signerFrom(key);
  const { clock, random } = phone;
  const said = await handInLeft({ api, deviceId, signer, left, clock, random });
  return { said, calls, left, signer };
}

test("what a lost key left goes to the server as it is, signed by the key that took its place", async () => {
  const { said, calls, left, signer } = await handedIn((sent) =>
    Response.json({ ...sent, acknowledged_through: 2 }),
  );
  expect([said, calls.length, await left.next(9)]).toEqual(["NOTHING_LEFT", 1, null]);
  const { url, init } = calls[0] ?? { url: "", init: {} };
  expect(url).toBe("https://api.test/device-events/left-behind");
  const body = init.body as Uint8Array;
  const sent = JSON.parse(new TextDecoder().decode(body)) as Record<string, unknown>;
  expect(sent).toMatchObject({ device_id: NEW_DEVICE.deviceId, left_by: DEVICE_ID });
  const signature = new Headers(init.headers).get("Device-Signature") ?? "";
  expect(isRequestSignedBy("left-behind", body, signature, signer)).toBe(true);
  expect(isRequestSignedBy("sync", body, signature, signer)).toBe(false);
});

test.each([
  ["NOT_AVAILABLE", () => new Response("{}", { status: 404 })],
  ["REFUSED", () => problem(409, "old_device_retired")],
  ["REFUSED", (sent: object) => Response.json({ ...sent, acknowledged_through: 0 })],
  [
    "NO_NETWORK",
    () => Response.json({ batch_id: "another", left_by: "x", acknowledged_through: 2 }),
  ],
] as const)("%s keeps every record and asks once", async (expected, answer) => {
  const { said, calls, left } = await handedIn(answer);
  expect([said, calls.length]).toEqual([expected, 1]);
  expect((await left.next(9))?.events).toHaveLength(2);
});
