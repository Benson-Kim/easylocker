import { expect, test, vi } from "vitest";

import { signerOf, toHex } from "./crypto";
import { EventLog } from "./eventLog";
import { CountingRandom, FakeClock, seedOf } from "./testing/fakes";
import { FakeServer } from "./testing/server";
import { DEVICE_ID, HOUR, movement, TestPhone, transfer } from "./testing/phone";
import { sequenceKey } from "./records";

vi.mock("@noble/curves/ed25519.js", () => import("./testing/nativeEd25519"));

async function phoneWith(count: number): Promise<TestPhone> {
  const phone = await TestPhone.paired();
  const core = await phone.open();
  for (let n = 1; n <= count; n += 1) await core.record(transfer(`event ${n}`));
  await phone.disk.idle();
  return phone;
}

test("the same key returns the first event, and refuses a different record", async () => {
  const phone = await phoneWith(1);
  const core = await phone.open();
  phone.clock.now += HOUR;
  const again = await core.record(transfer("event 1"));
  expect(again).toMatchObject({ sequence: 1, occurred_at_ms: phone.clock.now - HOUR });
  const other = { ...transfer("event 1"), payload: { ...movement, parcel_id: "parcel-2" } };
  await expect(core.record(other)).rejects.toMatchObject({ code: "KEY_REUSED" });
  expect(await phone.provenEvents()).toHaveLength(1);
});

test("two instances of the app on one store never take the same number", async () => {
  const phone = await phoneWith(1);
  const [one, two] = [await phone.open(), await phone.open()];
  const writes = Array.from({ length: 20 }, (_, n) =>
    (n % 2 === 0 ? one : two).record(transfer(`parallel ${n}`)),
  );
  const same = [one.record(transfer("same")), two.record(transfer("same"))];
  const written = await Promise.all(writes);
  const [a, b] = await Promise.all(same);
  expect(a).toEqual(b);
  expect(new Set(written.map(({ sequence }) => sequence)).size).toBe(20);
  expect(await phone.provenEvents()).toHaveLength(22);
});

test("a full disk refuses the record, keeps the rest and works again once there is room", async () => {
  const phone = await phoneWith(2);
  const core = await phone.open();
  phone.disk.capacity = 1;
  await expect(core.record(transfer("no room"))).rejects.toMatchObject({ code: "STORAGE_FULL" });
  phone.disk.capacity = Number.POSITIVE_INFINITY;
  expect(await phone.provenEvents()).toHaveLength(2);
  expect((await core.record(transfer("no room"))).sequence).toBe(3);
});

test("the clock is written as it reads, backwards or forwards", async () => {
  const phone = await phoneWith(1);
  const core = await phone.open();
  const start = phone.clock.now;
  phone.clock.now = start - 30 * 24 * HOUR;
  const back = await core.record(transfer("back"));
  phone.clock.now = start + 365 * 24 * HOUR;
  const ahead = await core.record(transfer("ahead"));
  expect([back.sequence, back.occurred_at_ms]).toEqual([2, start - 30 * 24 * HOUR]);
  expect([ahead.sequence, ahead.occurred_at_ms]).toEqual([3, phone.clock.now]);
  expect(await phone.provenEvents()).toHaveLength(3);
});

test("a changed caller object cannot change the stored event", async () => {
  const phone = await TestPhone.paired();
  const core = await phone.open();
  const holder = { kind: "RIDER" as const, id: "rider-1" };
  const pending = core.record({
    ...transfer("mutable"),
    payload: { ...movement, from_holder: holder },
  });
  holder.id = "someone else";
  await pending;
  expect(await phone.provenEvents()).toHaveLength(1);
});

test.each([
  ["head behind", (phone: TestPhone) => phone.disk.tamper("state", "head", () => null)],
  ["key missing", (phone: TestPhone) => phone.disk.tamper("event_keys", "event 2", () => null)],
  [
    "key pointing elsewhere",
    (phone: TestPhone) => phone.disk.tamper("event_keys", "event 2", () => sequenceKey(1)),
  ],
  [
    "key without an event",
    (phone: TestPhone) => phone.disk.tamper("event_keys", "stray", () => sequenceKey(9)),
  ],
])("start-up repairs: %s", async (_, harm) => {
  const phone = await phoneWith(3);
  harm(phone);
  const core = await phone.open();
  expect(core.log.health).toEqual({ state: "SOUND", repaired: true });
  expect((await core.record(transfer("event 2"))).sequence).toBe(2);
  expect((await core.record(transfer("stray"))).sequence).toBe(4);
  expect((await phone.open()).log.health).toEqual({ state: "SOUND", repaired: false });
});

const edited = (value: string) => value.replace("parcel-1", "parcel-2");
test.each([
  ["EVENT_ALTERED", 2, (p: TestPhone) => p.disk.tamper("events", sequenceKey(2), edited)],
  ["EVENT_ALTERED", 2, (p: TestPhone) => p.disk.tamper("events", sequenceKey(2), () => "{")],
  ["EVENT_MISSING", 2, (p: TestPhone) => p.disk.tamper("events", sequenceKey(2), () => null)],
  ["EVENT_MISSING", 1, (p: TestPhone) => p.disk.tamper("events", sequenceKey(1), () => null)],
  ["LAST_EVENTS_MISSING", 3, (p: TestPhone) => p.disk.tamper("events", sequenceKey(3), () => null)],
  ["LOG_MISSING", null, (p: TestPhone) => p.disk.records.clear()],
] as const)("start-up refuses: %s at %s", async (damage, sequence, harm) => {
  const phone = await phoneWith(3);
  harm(phone);
  const before = new Map(phone.disk.records);
  const core = await phone.open();
  expect(core.log.health).toEqual({ state: "DAMAGED", damage, sequence });
  await expect(core.record(transfer("new"))).rejects.toMatchObject({ code: "LOG_DAMAGED" });
  expect(phone.disk.records).toEqual(before);
  expect(await core.log.unacknowledged(10)).toHaveLength(sequence === null ? 0 : sequence - 1);
});

test("start-up refuses a log of another device or key", async () => {
  const { store, clock } = await phoneWith(1);
  const signer = signerOf("ed25519", seedOf(77));
  const wrongKey = await EventLog.open({
    deviceId: DEVICE_ID,
    signer,
    store,
    clock,
    random: new CountingRandom(),
  });
  expect(wrongKey.health).toMatchObject({ damage: "WRONG_KEY" });
  const wrongDevice = await EventLog.open({
    deviceId: "another",
    signer,
    store,
    clock,
    random: new CountingRandom(),
  });
  expect(wrongDevice.health).toMatchObject({ damage: "WRONG_DEVICE" });
  expect(await wrongDevice.unacknowledged(10)).toEqual([]);
});

test("nothing is stored when the signer returns a bad signature", async () => {
  const phone = await phoneWith(1);
  const good = signerOf(
    "ed25519",
    Uint8Array.from(Buffer.from(phone.keys.values.get("signing_seed") ?? "", "hex")),
  );
  const signer = { ...good, sign: async () => toHex(new Uint8Array(64)) };
  const { store } = phone;
  const log = await EventLog.open({
    deviceId: DEVICE_ID,
    signer,
    store,
    clock: new FakeClock(),
    random: new CountingRandom(),
  });
  const draft = { ...transfer("unsigned") };
  await expect(log.append(draft)).rejects.toMatchObject({ code: "SIGNING_FAILED" });
  expect(await phone.provenEvents()).toHaveLength(1);
});

test("only a checked code can write a proven hand-over or name a grant", async () => {
  const core = await (await TestPhone.paired()).open();
  const handover = { ...transfer("sly"), kind: "HANDOVER" as unknown as "TRANSFER" };
  await expect(core.record(handover)).rejects.toMatchObject({ code: "KIND_NOT_ALLOWED" });
  const named = { ...transfer("sly"), payload: { ...movement, grant_id: "grant-1" } };
  await expect(core.record(named)).rejects.toMatchObject({ code: "KIND_NOT_ALLOWED" });
  const broken = { ...transfer("sly"), payload: { ...movement, parcel_id: "" } };
  await expect(core.record(broken)).rejects.toMatchObject({ code: "BAD_PAYLOAD" });
});

test("an entry from paper keeps the time on the paper apart from the time of keying", async () => {
  const phone = await TestPhone.paired();
  const core = await phone.open();
  const payload = { ...movement, stated_at_ms: 5, keyed_by: "user-1", paper_code: "35042649" };
  const event = await core.record({ kind: "MANUAL", payload, idempotencyKey: "paper" });
  expect(event).toMatchObject({ occurred_at_ms: phone.clock.now, payload: { stated_at_ms: 5 } });
  const undated = { ...payload, stated_at_ms: null as unknown as number };
  await expect(
    core.record({ kind: "MANUAL", payload: undated, idempotencyKey: "undated" }),
  ).rejects.toMatchObject({ code: "BAD_PAYLOAD" });
});

test("events are read in pages, and each says whether the server holds it", async () => {
  const phone = await phoneWith(3);
  const server = new FakeServer();
  phone.transport = server;
  const core = await phone.open();
  await core.sync();
  await core.record(transfer("event 4"));
  const read = async (from: number, limit: number) =>
    (await core.log.after(from, limit)).map(({ event, isSent }) => [event.sequence, isSent]);
  expect(await read(0, 2)).toEqual([
    [1, true],
    [2, true],
  ]);
  expect(await read(2, 9)).toEqual([
    [3, true],
    [4, false],
  ]);
  expect(await read(4, 9)).toEqual([]);
});

test("what a recipient says about a payment is recorded as said, and names nothing else", async () => {
  const phone = await phoneWith(0);
  const core = await phone.open();
  const claim = { kind: "PAYMENT_CLAIMED", payload: { parcel_id: "parcel-1" } } as const;
  expect((await core.record({ ...claim, idempotencyKey: "claim" })).kind).toBe("PAYMENT_CLAIMED");
  const more = { ...claim, payload: { parcel_id: "parcel-1", paid: true }, idempotencyKey: "no" };
  await expect(core.record(more)).rejects.toMatchObject({ code: "BAD_PAYLOAD" });
});
