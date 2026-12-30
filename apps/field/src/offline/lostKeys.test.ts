import { expect, test, vi } from "vitest";

import { beginPairing, completePairing, readPairing, unpair } from "./pairing";
import type { KeyProtection } from "./ports";
import { type FieldStart, startField } from "./startField";
import { FakeHardwareKeys } from "./testing/hardwareKeys";
import { DEVICE_ID, REGISTRATION, TestPhone, transfer } from "./testing/phone";
import { FakeServer } from "./testing/server";

vi.mock("@noble/curves/ed25519.js", () => import("./testing/nativeEd25519"));

const NEW_DEVICE = { ...REGISTRATION, deviceId: "22222222-2222-4222-8222-222222222222" };

async function phoneWith(count: number): Promise<TestPhone> {
  const phone = await TestPhone.paired();
  const core = await phone.open();
  for (let n = 1; n <= count; n += 1) await core.record(transfer(`event ${n}`));
  await phone.disk.idle();
  return phone;
}

function requirePairAgain(start: FieldStart) {
  if (start.state !== "PAIR_AGAIN") throw new Error(`the phone is ${start.state}`);
  return start;
}

test("a phone that was never paired says so", async () => {
  expect((await new TestPhone().start()).state).toBe("NOT_PAIRED");
});

test.each([
  ["the signing key", ["signing_seed"]],
  ["the pairing", ["pairing"]],
  ["every secret", ["signing_seed", "pairing"]],
])("losing %s is reported with the device it was", async (_, names) => {
  const phone = await phoneWith(2);
  for (const name of names) phone.keys.values.delete(name);
  const start = requirePairAgain(await phone.start());
  expect(start.previous).toMatchObject({ deviceId: DEVICE_ID, alg: "ed25519" });
  expect(start.unsentEvents).toBe(2);
});

test("the marker holds the pairing and no secret", async () => {
  const phone = await phoneWith(0);
  const marker = JSON.parse(phone.marker.text ?? "");
  expect(marker).toEqual({
    deviceId: DEVICE_ID,
    keyId: expect.stringMatching(/^[0-9a-f]{32}$/),
    alg: "ed25519",
    claimedProtection: "APP_MEMORY",
    pairedAtMs: phone.clock.now,
  });
  expect(phone.marker.text).not.toContain(REGISTRATION.verifierKey);
  expect(phone.marker.text).not.toContain(phone.keys.values.get("signing_seed"));
});

test("a missing or damaged marker is written again while the secrets are there", async () => {
  const phone = await phoneWith(0);
  const original = phone.marker.text;
  for (const text of [null, "{", "{}"]) {
    phone.marker.text = text;
    expect((await phone.start()).state).toBe("READY");
    expect(phone.marker.text).toBe(original);
  }
  phone.marker.isBroken = true;
  expect((await phone.start()).state).toBe("READY");
});

test("without a readable marker the log still tells a loss from a new phone", async () => {
  const phone = await phoneWith(1);
  phone.keys.values.clear();
  phone.marker.text = null;
  expect(requirePairAgain(await phone.start()).previous?.deviceId).toBe(DEVICE_ID);
  phone.disk.records.clear();
  phone.marker.text = "damaged";
  expect(requirePairAgain(await phone.start())).toMatchObject({
    previous: null,
    unsentEvents: null,
  });
});

test("a secret store that cannot answer is an error, not a loss", async () => {
  const phone = await phoneWith(1);
  vi.spyOn(phone.keys, "read").mockRejectedValue(new Error("not now"));
  await expect(phone.start()).rejects.toThrow("not now");
});

test("after a loss: send what is signed, pair with a new key, name the old device", async () => {
  const phone = await phoneWith(3);
  const oldKey = await phone.signingKeys.find();
  phone.keys.values.clear();
  const server = new FakeServer();
  phone.transport = server;

  const { outbox, pairing } = requirePairAgain(await phone.start());
  await expect(beginPairing(pairing)).rejects.toMatchObject({ code: "UNSENT_EVENTS" });
  expect(phone.keys.values.size).toBe(0);

  expect((await outbox?.send())?.outcome).toBe("IN_SYNC");
  expect([...server.events.keys()]).toEqual([1, 2, 3]);
  expect(server.batches[0]?.device_id).toBe(DEVICE_ID);

  const request = await beginPairing(pairing);
  expect(request.key.publicKey).not.toBe(oldKey?.publicKey);
  expect(request.replaces).toMatchObject({
    deviceId: DEVICE_ID,
    reason: "KEY_LOST",
    lastSequence: 3,
  });
  await completePairing(pairing, NEW_DEVICE);

  const core = await phone.open();
  const event = await core.record(transfer("after"));
  expect(event).toMatchObject({ sequence: 1, device_id: NEW_DEVICE.deviceId });
  expect(phone.marker.text).toContain(NEW_DEVICE.deviceId);
});

test("a lost pairing never brings the old key back, even when that key survived", async () => {
  const phone = await phoneWith(0);
  const oldKey = await phone.signingKeys.find();
  phone.keys.values.delete("pairing");
  await expect(completePairing(phone.parts, NEW_DEVICE)).rejects.toMatchObject({
    code: "NOT_PAIRED",
  });
  const request = await beginPairing(phone.parts);
  expect(request.key.publicKey).not.toBe(oldKey?.publicKey);
  expect((await beginPairing(phone.parts)).key).toEqual(request.key);
  await expect(completePairing(phone.parts, REGISTRATION)).rejects.toMatchObject({
    code: "DEVICE_ID_REUSED",
  });
});

test("events that the server will not take block pairing until their number is accepted", async () => {
  const phone = await phoneWith(2);
  phone.keys.values.clear();
  const { pairing } = requirePairAgain(await phone.start());
  await expect(beginPairing(pairing, { unsentEvents: 1 })).rejects.toMatchObject({
    code: "UNSENT_EVENTS",
  });
  const discard = { unsentEvents: 2 };
  await beginPairing(pairing, discard);
  expect(requirePairAgain(await phone.start()).unsentEvents).toBe(2);
  await expect(completePairing(pairing, NEW_DEVICE)).rejects.toMatchObject({
    code: "UNSENT_EVENTS",
  });
  await completePairing(pairing, NEW_DEVICE, discard);
  expect((await phone.start()).state).toBe("READY");
});

test.each(["key", "disk", "marker"])(
  "pairing again can be interrupted at any %s write and then finished",
  async (place) => {
    const origin = await phoneWith(0);
    origin.keys.values.clear();
    for (let step = 1; ; step += 1) {
      expect(step).toBeLessThan(100);
      const phone = origin.cloned();
      const pairing = phone.parts;
      if (place === "key") phone.keys.failAt = step;
      if (place === "disk") phone.disk.failAt(step, "POWER");
      if (place === "marker") phone.marker.failAt = step;
      const pair = async () => {
        const request = await beginPairing(pairing);
        await completePairing(pairing, NEW_DEVICE);
        return request;
      };
      const isDone = await pair().then(
        () => true,
        () => false,
      );
      if (isDone) break;
      phone.disk.restart();
      phone.keys.failAt = 0;
      const start = await phone.start();
      if (start.state !== "READY") {
        expect(requirePairAgain(start).previous?.deviceId).toBe(DEVICE_ID);
        expect((await pair()).replaces?.deviceId).toBe(DEVICE_ID);
      }
      const core = await phone.open();
      expect(core.log.health.state).toBe("SOUND");
      expect((await core.record(transfer("x"))).device_id).toBe(NEW_DEVICE.deviceId);
    }
  },
  60_000,
);

test("a removed pairing is not a lost one", async () => {
  const phone = await phoneWith(0);
  await unpair(phone.parts);
  expect(await readPairing(phone.parts)).toEqual({ state: "NEVER_PAIRED" });
});

test.each<KeyProtection>(["STRONGBOX", "TEE", "KEYSTORE_SOFTWARE"])(
  "pairing records that the phone claims %s",
  async (protection) => {
    const phone = new TestPhone();
    phone.signingKeys = new FakeHardwareKeys(protection);
    const request = await beginPairing(phone.parts);
    expect(request).toMatchObject({ claimedProtection: protection, key: { alg: "p256" } });
    await completePairing(phone.parts, REGISTRATION);
    expect(JSON.parse(phone.marker.text ?? "")).toMatchObject({ claimedProtection: protection });
    expect([...phone.keys.values.keys()]).toEqual(["pairing"]);
  },
);

test("the events of a lost hardware key are still checked and sent", async () => {
  const phone = new TestPhone();
  phone.signingKeys = new FakeHardwareKeys("TEE");
  await beginPairing(phone.parts);
  await completePairing(phone.parts, REGISTRATION);
  const event = await (await phone.open()).record(transfer("one"));
  await phone.signingKeys.remove();
  const server = new FakeServer();
  phone.transport = server;
  const { outbox } = requirePairAgain(await phone.start());
  expect((await outbox?.send())?.outcome).toBe("IN_SYNC");
  expect(server.events.get(1)).toEqual(event);
});

test("a locked store stops the app and names the device from the marker", async () => {
  const phone = await phoneWith(2);
  phone.keys.values.clear();
  const { keys, signingKeys, marker, transport, clock, timer, random } = phone;
  const before = new Map(phone.disk.records);
  const start = await startField({
    ...{ keys, signingKeys, marker, transport, clock, timer, random },
    openStore: async () => ({ state: "LOCKED", reason: "KEY_MISSING" }),
  });
  expect(start).toEqual({
    state: "STORE_LOCKED",
    reason: "KEY_MISSING",
    previous: JSON.parse(phone.marker.text ?? ""),
  });
  expect(phone.keys.values.size).toBe(0);
  expect(phone.disk.records).toEqual(before);
});
