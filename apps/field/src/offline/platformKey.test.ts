import { expect, test, vi } from "vitest";

import { signerOf, toHex, verifierOf } from "./crypto";
import { GrantVault } from "./grantVault";
import { beginPairing, completePairing, loadPairing } from "./pairing";
import type { Algorithm } from "./ports";
import { CountingRandom, MemoryKeyStore, seedOf } from "./testing/fakes";
import { MemoryDisk, MemoryStore } from "./testing/memoryStore";
import { signGrantBatch } from "./wire/grantBatch";

vi.mock("@noble/curves/ed25519.js", () => import("./testing/nativeEd25519"));

const DEVICE = "device-1";
const body = { device_id: DEVICE, batch_sequence: 1, arm: [], revoke: [] };

async function pairedWith(platformKey: { alg: Algorithm; publicKey: string }) {
  const options = { keys: new MemoryKeyStore(), store: new MemoryStore(new MemoryDisk()) };
  await beginPairing(options.keys, new CountingRandom());
  const verifierKey = toHex(seedOf(1));
  await completePairing(options, { deviceId: DEVICE, platformKey, verifierKey });
  const pairing = await loadPairing(options.keys);
  if (pairing === null) throw new Error("pairing failed");
  return new GrantVault({ deviceId: DEVICE, platform: pairing.platform, store: options.store });
}

test.each(["ed25519", "p256"] as const)("only the paired %s key can arm codes", async (alg) => {
  const platform = signerOf(alg, seedOf(2));
  const vault = await pairedWith({ alg, publicKey: platform.publicKey });
  const other = signerOf(alg === "p256" ? "ed25519" : "p256", seedOf(2));
  const stranger = signerOf(alg, seedOf(3));
  const disguised = { ...stranger, keyId: platform.keyId };
  for (const signer of [other, stranger, disguised]) {
    await expect(vault.accept(await signGrantBatch(body, signer))).rejects.toMatchObject({
      code: "BATCH_REFUSED",
    });
  }
  const genuine = await signGrantBatch(body, platform);
  const renamed = { ...genuine, key_id: verifierOf(stranger).keyId };
  await expect(vault.accept(renamed)).rejects.toMatchObject({ code: "BATCH_REFUSED" });
  expect(await vault.accept(genuine)).toBe(1);
});

test("pairing refuses a platform key that does not fit its algorithm", async () => {
  const { publicKey } = signerOf("ed25519", seedOf(2));
  await expect(pairedWith({ alg: "p256", publicKey })).rejects.toMatchObject({
    code: "NOT_PAIRED",
  });
});
