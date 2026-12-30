import { expect, test } from "vitest";

import { fromHex, signerOf, verifierOf } from "../crypto";
import { seedOf } from "../testing/fakes";
import { FakeHardwareKeys } from "../testing/hardwareKeys";
import { signerFrom } from "../crypto";
import { deviceOf, readScenario, SCENARIOS, seedsOf } from "../testing/simulator";
import { isRequestSignedBy, requestMessage, signRequest } from "./deviceRequest";

/** As the simulator writes a request: sorted names, no spaces, everything outside ASCII escaped. */
function simulatorBody(value: unknown): Uint8Array {
  const sorted = (item: unknown): unknown => {
    if (Array.isArray(item)) return item.map(sorted);
    if (item === null || typeof item !== "object") return item;
    const entries = Object.entries(item).sort(([a], [b]) => (a < b ? -1 : 1));
    return Object.fromEntries(entries.map(([name, inner]) => [name, sorted(inner)]));
  };
  const text = JSON.stringify(sorted(value)).replace(
    /[^ -\u007f]/g,
    (unit) => `\\u${unit.charCodeAt(0).toString(16).padStart(4, "0")}`,
  );
  return new TextEncoder().encode(text);
}

const recorded = SCENARIOS.flatMap((name) =>
  readScenario(name).flatMap((line) => {
    if (line.type !== "batch") return [];
    const { request_signature: signature } = line as unknown as { request_signature: string };
    return [{ name, batch: line.batch, signature }];
  }),
);

test("the fixtures hold signed requests of every scenario", () => {
  expect(new Set(recorded.map(({ name }) => name))).toEqual(new Set(SCENARIOS));
});

test.each(recorded)("a request of $name has the signature the server checks", async (line) => {
  const { batch, signature, name } = line;
  const body = simulatorBody(batch);
  const signer = signerOf("ed25519", fromHex(seedsOf(batch.device_id).signing_seed));
  expect(await signRequest("sync", body, signer)).toBe(signature);
  const { key } = deviceOf(name, batch.device_id);
  const registered = verifierOf({ alg: key.alg, publicKey: key.public_key });
  expect(isRequestSignedBy("sync", body, signature, registered)).toBe(true);
  expect(isRequestSignedBy("pair", body, signature, registered)).toBe(false);
});

test("the message is the domain, the purpose and the body, with nothing after it", () => {
  const body = new TextEncoder().encode('{"a":"é"}');
  expect(new TextDecoder().decode(requestMessage("pair", body))).toBe(
    'easylocker/device-request/v1\npair\n{"a":"é"}',
  );
});

test("a hardware key's signature goes out as r and low s, and a wrong one is made again", async () => {
  const keys = new FakeHardwareKeys("TEE");
  const signer = signerFrom(await keys.create());
  keys.faults.push(seedOf(1));
  const body = new TextEncoder().encode("{}");
  const signature = await signRequest("sync", body, signer);
  expect(signature).toMatch(/^[0-9a-f]{128}$/);
  expect(isRequestSignedBy("sync", body, signature, signer)).toBe(true);
  expect(keys.signatures).toBe(2);
});
