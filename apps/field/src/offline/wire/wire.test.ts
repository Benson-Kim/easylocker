import { expect, test } from "vitest";

import { ed25519Signer, fromHex, toHex } from "../crypto";
import { encoding, readScenario, SCENARIOS, seedsOf } from "../testing/simulator";
import { ed25519 as native } from "../testing/nativeEd25519";
import { canonicalJson, framed, type JsonValue } from "./envelope";
import { eventHash, isEventSignedBy, parseEvent, signEvent, type DeviceEvent } from "./deviceEvent";
import { isGrantBatchSignedBy, parseGrantBatch } from "./grantBatch";
import { isPayloadOf } from "./payloads";

function withoutSignature(event: DeviceEvent) {
  const { signature, ...body } = event;
  return { signature, body };
}

test.each(encoding.events)("the simulator's bytes for $name", async (vector) => {
  const signer = ed25519Signer(fromHex(encoding.signing_seed));
  const { body } = withoutSignature(vector.wire);
  expect(signer.publicKey).toBe(encoding.public_key);
  expect(toHex(framed("easylocker/device-event/v1", body))).toBe(vector.signed_bytes_hex);
  expect(eventHash(vector.wire)).toBe(vector.hash);
  expect(await signEvent(body, signer)).toEqual(vector.wire);
  const byNode = native.sign(fromHex(vector.signed_bytes_hex), fromHex(encoding.signing_seed));
  expect(toHex(byNode)).toBe(vector.wire.signature);
});

test.each(SCENARIOS)("every signature in %s", async (name) => {
  const lines = readScenario(name);
  let events = 0;
  for (const line of lines) {
    if (line.type !== "batch") continue;
    for (const event of line.batch.events) {
      const signer = ed25519Signer(fromHex(seedsOf(event.device_id).signing_seed));
      const { signature, body } = withoutSignature(event);
      const isGenuine = (await signEvent(body, signer)).signature === signature;
      expect(isEventSignedBy(event, signer)).toBe(isGenuine);
      if (name !== "log-tampered") expect(isGenuine).toBe(true);
      if (name !== "malformed-event") expect(isPayloadOf(event.kind, event.payload)).toBe(true);
      events += 1;
    }
  }
  expect(events).toBeGreaterThan(0);
});

test("a tampered event and a malformed payload in the scenarios are noticed", () => {
  const events = (name: "log-tampered" | "malformed-event") =>
    readScenario(name).flatMap((line) => (line.type === "batch" ? line.batch.events : []));
  const signerOf = ({ device_id }: DeviceEvent) =>
    ed25519Signer(fromHex(seedsOf(device_id).signing_seed));
  expect(events("log-tampered").some((event) => !isEventSignedBy(event, signerOf(event)))).toBe(
    true,
  );
  expect(events("malformed-event").some(({ kind, payload }) => !isPayloadOf(kind, payload))).toBe(
    true,
  );
});

test("grant batches from the simulator are genuine, and changed ones are not", () => {
  const batches = SCENARIOS.flatMap((name) =>
    readScenario(name).flatMap((line) => (line.type === "grant_batch" ? [line.batch] : [])),
  );
  expect(batches.length).toBeGreaterThan(3);
  for (const batch of batches) {
    const key = ed25519Signer(fromHex(seedsOf(batch.device_id).platform_seed));
    expect(parseGrantBatch(batch)).toEqual(batch);
    expect(isGrantBatchSignedBy(batch, key)).toBe(true);
    const later = batch.arm.map((grant) => ({
      ...grant,
      expires_at_ms: grant.expires_at_ms + 1,
    }));
    const changed = { ...batch, arm: later, batch_sequence: batch.batch_sequence + 1 };
    expect(isGrantBatchSignedBy(changed, key)).toBe(false);
  }
});

test.each([
  ["a fraction", 1.5],
  ["not a number", Number.NaN],
  ["an unsafe number", 2 ** 53],
  ["half a surrogate pair", "\ud83d"],
  ["the other half", "x\ude00"],
  ["a field name beyond ASCII", { é: 1 }],
  ["a missing value", { a: undefined }],
])("%s cannot be signed", (_, value) => {
  expect(() => canonicalJson({ nested: [value as JsonValue] })).toThrow(
    expect.objectContaining({ code: "NOT_ENCODABLE" }),
  );
});

test("an event with a field too many or too few is not an event", () => {
  const event = encoding.events[0]?.wire;
  expect(parseEvent(event)).toEqual(event);
  expect(parseEvent({ ...event, extra: 1 })).toBeNull();
  expect(parseEvent({ ...event, prev_hash: undefined })).toBeNull();
  expect(parseEvent([event])).toBeNull();
  expect(parseEvent(null)).toBeNull();
});

test("the algorithm comes with the key, and the event never picks it", async () => {
  const event = encoding.events[0]?.wire as DeviceEvent;
  const { body } = withoutSignature(event);
  const seen: string[] = [];
  const other = {
    publicKey: "another kind of key",
    sign: async () => "ab".repeat(64),
    accepts: (message: Uint8Array, signature: string) => {
      seen.push(toHex(message));
      return signature === "ab".repeat(64);
    },
  };
  const signed = await signEvent(body, other);
  expect(isEventSignedBy(signed, other)).toBe(true);
  expect(isEventSignedBy(event, other)).toBe(false);
  expect(seen[0]).toBe(encoding.events[0]?.signed_bytes_hex);
  const upperCase = { ...signed, signature: signed.signature.toUpperCase() };
  expect(isEventSignedBy(upperCase, { ...other, accepts: () => true })).toBe(false);
});
