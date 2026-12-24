import { expect, test, vi } from "vitest";

import type { FieldCore } from "./fieldCore";
import { beginPairing, completePairing, readPairing, unpair } from "./pairing";
import type { Fault } from "./testing/memoryStore";
import {
  DEVICE_ID,
  GRANT_ID,
  HOUR,
  RIGHT_CODE,
  TestPhone,
  transfer,
  WRONG_CODE,
} from "./testing/phone";
import { FakeServer } from "./testing/server";

vi.mock("@noble/curves/ed25519.js", () => import("./testing/nativeEd25519"));

const FAULTS: readonly Fault[] = ["ERROR", "POWER"];

vi.setConfig({ testTimeout: 60_000 });

/** Runs `act` once for every step it takes, failing a different step each time. */
async function atEveryStep(
  fault: Fault,
  prepare: (phone: TestPhone) => void,
  act: (core: FieldCore, phone: TestPhone) => Promise<unknown>,
  check: (phone: TestPhone, resolved: boolean) => Promise<void>,
): Promise<number> {
  const start = await phoneWithHistory();
  for (let step = 1; ; step += 1) {
    const phone = start.cloned();
    prepare(phone);
    const core = await phone.open();
    await phone.disk.idle();
    const before = phone.disk.steps;
    phone.disk.failAt(step, fault);
    const resolved = await act(core, phone).then(
      () => true,
      () => false,
    );
    const reached = phone.disk.steps - before >= step;
    await check(phone, resolved);
    if (!reached) return step - 1;
  }
}

async function phoneWithHistory(): Promise<TestPhone> {
  const phone = await TestPhone.paired();
  const core = await phone.open();
  await core.grants.accept(await phone.grantBatch([await phone.grant()]));
  await core.record(transfer("first"));
  await core.record(transfer("second"));
  await phone.disk.idle();
  return phone;
}

test.each(FAULTS)("recording survives a %s at every step", async (fault) => {
  const steps = await atEveryStep(
    fault,
    () => undefined,
    (core) => core.record(transfer("third")),
    async (phone, resolved) => {
      const found = (await phone.provenEvents()).filter((e) => e.idempotency_key === "third");
      if (resolved) expect(found).toHaveLength(1);
      const again = await (await phone.open()).record(transfer("third"));
      if (found[0] !== undefined) expect(again).toEqual(found[0]);
      const events = await phone.provenEvents();
      expect(events.map(({ sequence }) => sequence)).toEqual([1, 2, 3]);
      const next = await (await phone.open()).record(transfer("fourth"));
      expect(next.sequence).toBe(4);
    },
  );
  expect(steps).toBeGreaterThan(8);
});

test.each(FAULTS)("a right code and its hand-over survive a %s together", async (fault) => {
  const request = { grantId: GRANT_ID, entry: RIGHT_CODE, idempotencyKey: "release" };
  const steps = await atEveryStep(
    fault,
    () => undefined,
    (core) => core.checkCode(request),
    async (phone, resolved) => {
      const written = (await phone.provenEvents()).filter(({ kind }) => kind === "HANDOVER");
      if (resolved) expect(written).toHaveLength(1);
      const again = await (await phone.open()).checkCode(request);
      expect(again.outcome).toBe("ACCEPTED");
      const other = await (
        await phone.open()
      ).checkCode({ ...request, idempotencyKey: "someone else" });
      expect(other).toMatchObject({ outcome: "ALREADY_USED", usedBySequence: 3 });
      const handovers = (await phone.provenEvents()).filter(({ kind }) => kind === "HANDOVER");
      expect(handovers).toHaveLength(1);
    },
  );
  expect(steps).toBeGreaterThan(12);
});

test.each(FAULTS)("no wrong guess is shown without being counted, at any %s", async (fault) => {
  await atEveryStep(
    fault,
    () => undefined,
    (core) => core.checkCode({ grantId: GRANT_ID, entry: WRONG_CODE, idempotencyKey: "guess" }),
    async (phone, resolved) => {
      const events = await phone.provenEvents();
      const rejected = events.filter(({ kind }) => kind === "CODE_REJECTED").length;
      if (resolved) expect(rejected).toBe(1);
      const core = await phone.open();
      for (let guess = rejected; guess < 5; guess += 1) {
        const idempotencyKey = `guess ${guess}`;
        const entry = WRONG_CODE;
        const result = await core.checkCode({ grantId: GRANT_ID, entry, idempotencyKey });
        expect(result.outcome).toBe("WRONG_CODE");
      }
      const last = { grantId: GRANT_ID, entry: RIGHT_CODE, idempotencyKey: "last" };
      expect((await core.checkCode(last)).outcome).toBe("LOCKED");
    },
  );
});

test.each(FAULTS)("a grant batch is taken whole or not at all, at any %s", async (fault) => {
  const grantId = "00000000-0000-4000-8000-000000000001";
  const batches = new Map<TestPhone, unknown>();
  await atEveryStep(
    fault,
    () => undefined,
    async (core, phone) => {
      const batch = await phone.grantBatch([await phone.grant({ grantId })], [GRANT_ID]);
      batches.set(phone, batch);
      await core.grants.accept(batch);
    },
    async (phone, resolved) => {
      const core = await phone.restart();
      const held = (await core.grants.armed()).map(({ grant_id }) => grant_id);
      expect([[grantId], ...(resolved ? [] : [[GRANT_ID]])]).toContainEqual(held);
      expect(await core.grants.accept(batches.get(phone))).toBe(2);
      expect((await core.grants.armed()).map(({ grant_id }) => grant_id)).toEqual([grantId]);
    },
  );
});

test.each(FAULTS)("sync and retention lose nothing at any %s", async (fault) => {
  const server = new Map<TestPhone, FakeServer>();
  const steps = await atEveryStep(
    fault,
    (phone) => {
      const link = new FakeServer();
      link.timeMs = phone.clock.now;
      server.set(phone, link);
      phone.transport = link;
      const sync = {
        ...phone.settings.sync,
        batchSize: 1,
        retention: { minKept: 1, maxKept: 1, maxAgeMs: HOUR },
      };
      phone.settings = { ...phone.settings, sync };
    },
    (core) => core.sync(),
    async (phone) => {
      const link = server.get(phone);
      await phone.provenEvents();
      const core = await phone.open();
      expect((await core.sync()).outcome).toBe("IN_SYNC");
      const third = await core.record(transfer("third"));
      expect(third.sequence).toBe(3);
      expect((await core.sync()).outcome).toBe("IN_SYNC");
      expect([...(link?.events.keys() ?? [])]).toEqual([1, 2, 3]);
      expect(link?.conflicting).toEqual([]);
      await phone.provenEvents();
    },
  );
  expect(steps).toBeGreaterThan(20);
});

test.each(FAULTS)("a repair interrupted by a %s is finished at the next start", async (fault) => {
  const start = await phoneWithHistory();
  for (let step = 1; ; step += 1) {
    const phone = start.cloned();
    phone.disk.tamper("state", "head", () => null);
    phone.disk.tamper("event_keys", "first", () => null);
    const before = phone.disk.steps;
    phone.disk.failAt(step, fault);
    const opened = await phone.open().catch(() => null);
    const reached = phone.disk.steps - before >= step;
    if (opened !== null) expect(opened.log.health.state).toBe("SOUND");
    const core = await phone.restart();
    expect(core.log.health.state).toBe("SOUND");
    expect((await core.record(transfer("first"))).sequence).toBe(1);
    expect((await core.record(transfer("third"))).sequence).toBe(3);
    if (!reached) break;
  }
});

test("pairing can be interrupted anywhere and then finished", async () => {
  const registration = {
    deviceId: DEVICE_ID,
    platformKey: { alg: "ed25519", publicKey: "ab".repeat(32) } as const,
    verifierKey: "cd".repeat(32),
  };
  const failures = [
    ...["key 1", "key 2"],
    ...Array.from({ length: 18 }, (_, index) => `disk ${index + 1}`),
  ];
  for (const failure of failures) {
    const phone = new TestPhone();
    const [where, step] = failure.split(" ");
    if (where === "key") phone.keys.failAt = Number(step);
    else phone.disk.failAt(Number(step), "POWER");
    const pair = async () => {
      const { key } = await beginPairing(phone.parts);
      await completePairing(phone.parts, registration);
      return key;
    };
    await expect(pair()).rejects.toMatchObject({ code: "STORAGE_FAILED" });
    phone.disk.restart();
    expect((await readPairing(phone.parts)).state).toBe("NEVER_PAIRED");
    const key = await pair();
    expect(await readPairing(phone.parts)).toMatchObject({ pairing: { signer: key } });
    expect((await phone.open()).log.health).toEqual({ state: "SOUND", repaired: false });
  }
});

test("unpairing is refused over unsent events, and can be finished after a crash", async () => {
  const phone = await phoneWithHistory();
  await expect(unpair(phone.parts)).rejects.toMatchObject({ code: "UNSENT_EVENTS" });
  await expect(unpair(phone.parts, { unsentEvents: 1 })).rejects.toMatchObject({
    code: "UNSENT_EVENTS",
  });
  expect(await phone.provenEvents()).toHaveLength(2);
  phone.keys.failAt = 1;
  await expect(unpair(phone.parts, { unsentEvents: 2 })).rejects.toMatchObject({
    code: "STORAGE_FAILED",
  });
  const core = await phone.restart();
  expect(core.log.health).toMatchObject({ damage: "LOG_MISSING" });
  await expect(core.record(transfer("x"))).rejects.toMatchObject({ code: "LOG_DAMAGED" });
  await unpair(phone.parts);
  expect((await readPairing(phone.parts)).state).toBe("NEVER_PAIRED");
});
