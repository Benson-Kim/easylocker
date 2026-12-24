import { expect, test } from "vitest";

import { signerOf, verifierOf } from "../crypto";
import { deviceOf, readScenario, SCENARIOS } from "../testing/simulator";
import { seedOf } from "../testing/fakes";
import { parseAnswer } from "./batch";
import { type DeviceEvent, isEventSignedBy, parseEvent, signEvent } from "./deviceEvent";
import { canonicalJson, type JsonValue } from "./envelope";
import { isGrantBatchSignedBy, parseGrantBatch } from "./grantBatch";
import { isPayloadOf } from "./payloads";

type ScenarioName = (typeof SCENARIOS)[number];

const batchesIn = (name: ScenarioName) =>
  readScenario(name).flatMap((line) => (line.type === "batch" ? [line] : []));

const eventsIn = (name: ScenarioName) => batchesIn(name).flatMap(({ batch }) => batch.events);

test.each(SCENARIOS)("every event and answer in %s", (name) => {
  const lines = batchesIn(name);
  expect(lines.length).toBeGreaterThan(0);
  for (const { batch, expected_ack: answer } of lines) {
    expect(parseAnswer(answer, batch)).toEqual(answer);
    const { key } = deviceOf(name, batch.device_id);
    const verifier = verifierOf({ alg: key.alg, publicKey: key.public_key });
    expect(verifier.keyId).toBe(key.key_id);
    for (const event of batch.events) {
      expect(parseEvent(event)).toEqual(event);
      if (name !== "log-tampered") expect(isEventSignedBy(event, verifier)).toBe(true);
      if (name !== "malformed-event") expect(isPayloadOf(event.kind, event.payload)).toBe(true);
    }
  }
});

test("a tampered event and a malformed payload in the scenarios are noticed", () => {
  const isGenuine = (event: DeviceEvent) => {
    const { key } = deviceOf("log-tampered", event.device_id);
    return isEventSignedBy(event, verifierOf({ alg: key.alg, publicKey: key.public_key }));
  };
  expect(eventsIn("log-tampered").every(isGenuine)).toBe(false);
  const isWellFormed = ({ kind, payload }: DeviceEvent) => isPayloadOf(kind, payload);
  expect(eventsIn("malformed-event").every(isWellFormed)).toBe(false);
});

test("grant batches from the simulator are genuine, and changed ones are not", () => {
  const batches = SCENARIOS.flatMap((name) =>
    readScenario(name).flatMap((line) =>
      line.type === "grant_batch" ? [{ name, batch: line.batch }] : [],
    ),
  );
  expect(batches.length).toBeGreaterThan(3);
  for (const { name, batch } of batches) {
    const { platform_key: key } = deviceOf(name, batch.device_id);
    const platform = verifierOf({ alg: key.alg, publicKey: key.public_key });
    expect(parseGrantBatch(batch)).toEqual(batch);
    expect(isGrantBatchSignedBy(batch, platform)).toBe(true);
    const later = batch.arm.map((grant) => ({
      ...grant,
      expires_at_ms: grant.expires_at_ms + 1,
    }));
    const changed = { ...batch, arm: later, batch_sequence: batch.batch_sequence + 1 };
    expect(isGrantBatchSignedBy(changed, platform)).toBe(false);
  }
});

test.each([
  ["not a number", Number.NaN],
  ["the second half of a surrogate pair", "x\ude00"],
  ["a missing value", { a: undefined }],
])("%s cannot be signed", (_, value) => {
  expect(() => canonicalJson({ nested: [value as JsonValue] })).toThrow(
    expect.objectContaining({ code: "NOT_ENCODABLE" }),
  );
});

test("lists count as levels", () => {
  const nested = (levels: number): JsonValue => (levels === 0 ? 1 : [nested(levels - 1)]);
  expect(canonicalJson(nested(16))).toBe(`${"[".repeat(16)}1${"]".repeat(16)}`);
  expect(() => canonicalJson(nested(17))).toThrow(
    expect.objectContaining({ code: "NOT_ENCODABLE" }),
  );
});

test("a body cannot choose the algorithm or the key it is signed with", async () => {
  const signer = signerOf("ed25519", seedOf(3));
  const [event] = eventsIn("phone-offline-all-day") as [DeviceEvent];
  const claimed = { ...event, alg: "p256", key_id: "0".repeat(32) } as const;
  expect(await signEvent(claimed, signer)).toMatchObject({ alg: "ed25519", key_id: signer.keyId });
});

test.each([
  ["ed25519", "ab".repeat(31)],
  ["ed25519", "AB".repeat(32)],
  ["p256", `02${"ab".repeat(32)}`],
  ["p256", "ab".repeat(65)],
] as const)("a key of the wrong form for %s is refused", (alg, publicKey) => {
  expect(() => verifierOf({ alg, publicKey })).toThrow(
    expect.objectContaining({ code: "BAD_KEY" }),
  );
});
