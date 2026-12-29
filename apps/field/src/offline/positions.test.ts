import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";

import { positionText } from "@easylocker/rules";
import { expect, test, vi } from "vitest";

import { sha256Hex } from "./crypto";
import type { FieldRecord } from "./recorder";
import { POSITIONS } from "./records";
import { movement, TestPhone } from "./testing/phone";
import { FakeServer } from "./testing/server";
import { SIGNS_HASH } from "./wire/payloads";

vi.mock("@noble/curves/ed25519.js", () => import("./testing/nativeEd25519"));

const GATE = { lat_e7: -12_676_543, lon_e7: 368_108_765, accuracy_m: 12 };
const taking = (idempotencyKey: string, position: typeof GATE | null = GATE) =>
  ({
    kind: "TRANSFER",
    payload: { ...movement, position, distance_to_place_m: 20 },
    idempotencyKey,
  }) satisfies FieldRecord<"TRANSFER">;

async function phoneOn(server: FakeServer) {
  const phone = await TestPhone.paired();
  phone.transport = server;
  const core = await phone.open();
  await core.record(taking("before anything was heard", null));
  await core.sync();
  return { phone, core };
}

function newServer(): FakeServer {
  const server = new FakeServer();
  server.accepts = [SIGNS_HASH];
  return server;
}

const storedSpots = (phone: TestPhone) =>
  phone.store.transaction(async (tx) => (await tx.list(POSITIONS, { limit: 10 })).length);

test("the signed record holds a hash, and the position goes beside it once", async () => {
  const server = newServer();
  const { phone, core } = await phoneOn(server);

  const event = await core.record(taking("one"));
  expect(JSON.stringify(event)).not.toContain("12676543");
  expect(event.payload).not.toHaveProperty("position");
  await core.sync();

  const batch = server.batches.at(-1);
  const [spot] = batch?.positions ?? [];
  expect(spot).toMatchObject(GATE);
  const text = positionText({
    latE7: GATE.lat_e7,
    lonE7: GATE.lon_e7,
    accuracyM: GATE.accuracy_m,
    salt: spot?.salt ?? "",
  });
  expect(event.payload.position_hash).toBe(createHash("sha256").update(text).digest("hex"));
  expect(await storedSpots(phone)).toBe(0);
});

test("an earlier server gets the older form and no word about positions", async () => {
  const server = new FakeServer();
  const { core } = await phoneOn(server);
  const event = await core.record(taking("one"));
  await core.sync();
  expect(event.payload).toMatchObject({ position: GATE });
  expect(server.batches.at(-1)).not.toHaveProperty("positions");
});

test("a position waits with its record through a restart and a lost answer", async () => {
  const server = newServer();
  const { phone, core } = await phoneOn(server);
  await core.record(taking("one"));
  const again = await phone.restart();
  expect(await storedSpots(phone)).toBe(1);
  await again.sync();
  expect(server.batches.at(-1)?.positions).toHaveLength(1);
});

test("pressing twice is one record, also after the position is gone", async () => {
  const { core } = await phoneOn(newServer());
  const first = await core.record(taking("one"));
  expect(await core.record(taking("one"))).toEqual(first);
  const moved = taking("one", { ...GATE, lat_e7: GATE.lat_e7 + 1 });
  await expect(core.record(moved)).rejects.toMatchObject({ code: "KEY_REUSED" });
  await core.sync();
  expect(await core.record(taking("one"))).toEqual(first);
});

test("two records at one gate have two hashes, and none has a hash without a position", async () => {
  const { core } = await phoneOn(newServer());
  const one = await core.record(taking("one"));
  const two = await core.record(taking("two"));
  const none = await core.record(taking("three", null));
  expect(one.payload.position_hash).not.toBe(two.payload.position_hash);
  expect(none.payload.position_hash).toBeNull();
});

test("the position of a visit is taken out of the visit", async () => {
  const server = newServer();
  const { core } = await phoneOn(server);
  const visit = {
    id: "stop",
    arrived_at_ms: 1,
    waited_ms: 1,
    has_number: false,
    calls: [],
    left_because: null,
    position: GATE,
    distance_to_place_m: null,
    evidence_refs: [],
  };
  const payload = { parcel_id: "p", leg_id: null, reason: "UNSAFE" as const, visit };
  const event = await core.record({ kind: "ATTEMPT_FAILED", payload, idempotencyKey: "v" });
  await core.sync();
  expect(event.payload.visit).not.toHaveProperty("position");
  expect(event.payload.visit).toHaveProperty("position_hash");
  expect(server.batches.at(-1)?.positions).toHaveLength(1);
});

test("this phone makes the hash that the shared vectors fix", () => {
  const url = new URL("../../../../packages/rules/vectors/position/hash.json", import.meta.url);
  const { cases } = JSON.parse(readFileSync(url, "utf8")) as {
    cases: { input: typeof GATE & { salt: string }; expected: string }[];
  };
  for (const { input, expected } of cases) {
    const { lat_e7: latE7, lon_e7: lonE7, accuracy_m: accuracyM, salt } = input;
    const text = positionText({ latE7, lonE7, accuracyM, salt });
    expect(sha256Hex(new TextEncoder().encode(text))).toBe(expected);
  }
});
