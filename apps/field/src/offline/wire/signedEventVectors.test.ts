import { expect, test } from "vitest";

import { fromHex, sha256Hex, signerOf, toHex, verifierOf } from "../crypto";
import { OfflineError } from "../errors";
import {
  type CanonicalCase,
  casesOf,
  type ReadCase,
  rulesWithVectors,
} from "../testing/signedEventVectors";
import { eventHash, isEventSignedBy, parseEvent, signEvent } from "./deviceEvent";
import { canonicalJson, framed, type JsonValue } from "./envelope";

function canonical({ json }: CanonicalCase["input"]): CanonicalCase["expected"] {
  try {
    const text = canonicalJson(JSON.parse(json) as JsonValue);
    return { canonical: text, sha256: sha256Hex(new TextEncoder().encode(text)) };
  } catch (error) {
    if (error instanceof OfflineError) return { error: "INVALID_INPUT" };
    throw error;
  }
}

function read({ alg, public_key, event_json }: ReadCase["input"]): ReadCase["expected"] {
  const event = parseEvent(JSON.parse(event_json));
  if (event === null) return { accepted: false, reason: "MALFORMED", hash: null };
  if (!isEventSignedBy(event, verifierOf({ alg, publicKey: public_key }))) {
    return { accepted: false, reason: "BAD_SIGNATURE", hash: null };
  }
  return { accepted: true, reason: null, hash: eventHash(event) };
}

test("every part of the format has vectors", () => {
  expect(rulesWithVectors).toEqual(new Set(["canonical_json", "sign_event", "read_event"]));
  expect(new Set(casesOf("sign_event").map(({ input }) => input.alg))).toEqual(
    new Set(["ed25519", "p256"]),
  );
});

test.each(casesOf("canonical_json"))("canonical form: $name", ({ input, expected }) => {
  expect(canonical(input)).toEqual(expected);
});

test.each(casesOf("sign_event"))("$input.alg: $name", async ({ input, expected }) => {
  const signer = signerOf(input.alg, fromHex(input.private_key_hex));
  expect(signer.publicKey).toBe(expected.public_key);
  expect(signer.keyId).toBe(expected.key_id);
  const event = await signEvent(input.event, signer);
  const { signature, ...body } = event;
  expect(toHex(framed("easylocker/device-event/v1", body))).toBe(expected.signed_bytes_hex);
  expect(eventHash(event)).toBe(expected.hash);
  expect(parseEvent(event)).toEqual(event);
  expect({ ...event, signature: "" }).toEqual({ ...expected.event, signature: "" });
  expect(isEventSignedBy(event, signer)).toBe(true);
  expect(isEventSignedBy(expected.event, signer)).toBe(true);
  if (input.alg === "ed25519") expect(signature).toBe(expected.event.signature);
});

test.each(casesOf("read_event"))("$name", ({ input, expected }) => {
  expect(read(input)).toEqual(expected);
});
