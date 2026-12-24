import { expect, test, vi } from "vitest";

import { NO_CIRCUMSTANCES } from "./wire/payloads";
import type { FieldCore } from "./fieldCore";
import {
  GRANT_ID,
  type GrantOptions,
  HOUR,
  RIGHT_CODE,
  TestPhone,
  transfer,
  WRONG_CODE,
} from "./testing/phone";
import { FakeServer } from "./testing/server";

vi.mock("@noble/curves/ed25519.js", () => import("./testing/nativeEd25519"));

async function armedPhone(options: GrantOptions = {}): Promise<TestPhone> {
  const phone = await TestPhone.paired();
  const core = await phone.open();
  await core.grants.accept(await phone.grantBatch([await phone.grant(options)]));
  return phone;
}

let checks = 0;
function check(core: FieldCore, entry = RIGHT_CODE) {
  checks += 1;
  return core.checkCode({ grantId: GRANT_ID, entry, idempotencyKey: `check ${checks}` });
}

test("a right code writes the hand-over the grant describes", async () => {
  const phone = await armedPhone();
  const circumstances = {
    ...NO_CIRCUMSTANCES,
    position: { lat_e7: -12_920_000, lon_e7: 368_219_000, accuracy_m: 12 },
  };
  const core = await phone.open();
  const { event, outcome } = await core.checkCode({
    grantId: GRANT_ID,
    entry: RIGHT_CODE,
    idempotencyKey: "k",
    circumstances,
  });
  expect(outcome).toBe("ACCEPTED");
  expect(event).toMatchObject({
    kind: "HANDOVER",
    payload: { grant_id: GRANT_ID, handover_id: "handover-9", position: circumstances.position },
  });
  const bad = { ...circumstances, distance_to_place_m: 1.5 };
  const other = await (await armedPhone()).open();
  const request = { grantId: GRANT_ID, entry: RIGHT_CODE, idempotencyKey: "k", circumstances: bad };
  await expect(other.checkCode(request)).rejects.toMatchObject({ code: "BAD_PAYLOAD" });
  expect((await check(other)).outcome).toBe("ACCEPTED");
});

test("attempts are counted across restarts and lock at the limit", async () => {
  const phone = await armedPhone();
  for (let attempt = 1; attempt <= 5; attempt += 1) {
    expect((await check(await phone.restart(), WRONG_CODE)).outcome).toBe("WRONG_CODE");
  }
  expect((await check(await phone.restart())).outcome).toBe("LOCKED");
  const kinds = (await phone.provenEvents()).map(({ kind }) => kind);
  expect(kinds).toEqual(Array.from({ length: 6 }, () => "CODE_REJECTED"));
});

test("guesses at two instances at once share one count", async () => {
  const phone = await armedPhone();
  const cores = [await phone.open(), await phone.open()] as const;
  const results = await Promise.all(
    Array.from({ length: 12 }, (_, n) => check(cores[n % 2 === 0 ? 0 : 1], WRONG_CODE)),
  );
  expect(results.filter(({ outcome }) => outcome === "WRONG_CODE")).toHaveLength(5);
  expect(results.filter(({ outcome }) => outcome === "LOCKED")).toHaveLength(7);
});

test("asking again with the same key does not count again or check again", async () => {
  const phone = await armedPhone();
  const core = await phone.open();
  const request = { grantId: GRANT_ID, entry: WRONG_CODE, idempotencyKey: "one try" };
  for (let n = 0; n < 9; n += 1) expect((await core.checkCode(request)).outcome).toBe("WRONG_CODE");
  expect((await check(core)).outcome).toBe("ACCEPTED");
  await expect(core.checkCode({ ...request, grantId: "other" })).rejects.toMatchObject({
    code: "KEY_REUSED",
  });
});

test("a used code stays used after a restart, a new push and a clock set back", async () => {
  const phone = await armedPhone();
  await check(await phone.open());
  const core = await phone.restart();
  phone.clock.now -= 5 * 24 * HOUR;
  await core.grants.accept(await phone.grantBatch([await phone.grant({ notBeforeMs: 1 })]));
  expect(await check(core)).toMatchObject({ outcome: "ALREADY_USED", usedBySequence: 1 });
});

test("expired and early codes are refused, and setting the clock back does not help", async () => {
  const phone = await armedPhone();
  const start = phone.clock.now;
  const core = await phone.open();
  phone.clock.now = start - 2 * HOUR;
  expect((await check(core)).outcome).toBe("NOT_YET_VALID");
  phone.clock.now = start + 73 * HOUR;
  expect((await check(core)).outcome).toBe("EXPIRED");
  phone.clock.now = start;
  expect((await check(core)).outcome).toBe("EXPIRED");
});

test("server time frees codes that a clock running ahead had expired", async () => {
  const phone = await armedPhone();
  const server = new FakeServer();
  phone.transport = server;
  const core = await phone.open();
  const start = phone.clock.now;
  phone.clock.now = start + 365 * 24 * HOUR;
  expect((await check(core)).outcome).toBe("EXPIRED");
  phone.clock.now = start;
  server.timeMs = start;
  await core.sync();
  expect((await check(core)).outcome).toBe("ACCEPTED");
});

test("a revoked grant keeps no verifier and gives no answer", async () => {
  const phone = await armedPhone();
  const core = await phone.open();
  const { verifier } = await phone.grant();
  expect([...phone.disk.records.values()].join()).toContain(verifier);
  await core.grants.accept(await phone.grantBatch([], [GRANT_ID]));
  expect([...phone.disk.records.values()].join()).not.toContain(verifier);
  await expect(check(core)).rejects.toMatchObject({ code: "GRANT_NOT_ARMED" });
  expect(await core.grants.armed()).toEqual([]);
});

test("grant batches are refused when forged, misdirected or out of order", async () => {
  const phone = await armedPhone();
  const core = await phone.open();
  const second = await phone.grantBatch([await phone.grant()]);
  const third = await phone.grantBatch([]);
  const refused = [
    { ...second, revoke: [GRANT_ID] },
    { ...second, device_id: "another" },
    { ...second, signature: "0".repeat(128) },
    { ...second, extra: true },
    null,
  ];
  for (const batch of refused) {
    await expect(core.grants.accept(batch)).rejects.toMatchObject({ code: "BATCH_REFUSED" });
  }
  await expect(core.grants.accept(third)).rejects.toMatchObject({ code: "BATCH_MISSING" });
  expect(await core.grants.accept(second)).toBe(2);
  expect(await core.grants.accept(second)).toBe(2);
  expect(await core.grants.accept(third)).toBe(3);
});

test.each([
  ["a locker deposit", { purpose: "DEPOSIT" as const }],
  ["a compartment", { compartmentId: "compartment-1" }],
])("a grant for %s cannot be used on a phone", async (_, options) => {
  const phone = await armedPhone(options);
  await expect(check(await phone.open())).rejects.toMatchObject({ code: "GRANT_NOT_ARMED" });
  expect(await phone.provenEvents()).toEqual([]);
});

test("typed codes reach neither the disk nor an error", async () => {
  const phone = await armedPhone();
  const core = await phone.open();
  const typed = { code: "73915528", phoneSuffix: "9046" };
  await check(core, typed);
  phone.disk.capacity = 1;
  const error = await check(core, typed).catch((caught: unknown) => caught);
  expect(error).toMatchObject({ code: "STORAGE_FULL" });
  const traces = [...phone.disk.records.values(), String(error), JSON.stringify(error)].join();
  expect(traces).not.toContain(typed.code);
  expect(traces).not.toContain(`"${typed.phoneSuffix}"`);
});

test("old grants are forgotten by server time only", async () => {
  const phone = await armedPhone();
  const server = new FakeServer();
  phone.transport = server;
  const core = await phone.open();
  const start = phone.clock.now;
  await check(core);
  phone.clock.now = start + 365 * 24 * HOUR;
  await core.record(transfer("a"));
  await core.sync();
  expect(phone.disk.records.has(`grants\u0000${GRANT_ID}`)).toBe(true);
  server.timeMs = phone.clock.now;
  await core.record(transfer("b"));
  await core.sync();
  expect(phone.disk.records.has(`grants\u0000${GRANT_ID}`)).toBe(false);
  expect(phone.disk.records.get("state\u0000codes")).not.toContain(GRANT_ID);
});
