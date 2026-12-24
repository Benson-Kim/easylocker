import { expect, test, vi } from "vitest";

import { signerOf, toHex, verifierOf } from "./crypto";
import { GrantVault } from "./grantVault";
import { beginPairing, completePairing, readPairing } from "./pairing";
import type { Algorithm } from "./ports";
import { seedOf } from "./testing/fakes";
import { TestPhone } from "./testing/phone";
import { signGrantBatch } from "./wire/grantBatch";

vi.mock("@noble/curves/ed25519.js", () => import("./testing/nativeEd25519"));

const DEVICE = "device-1";
const body = { device_id: DEVICE, batch_sequence: 1, arm: [], revoke: [] };

async function pairedWith(platformKey: { alg: Algorithm; publicKey: string }) {
  const { parts } = new TestPhone();
  await beginPairing(parts);
  const verifierKey = toHex(seedOf(1));
  await completePairing(parts, { deviceId: DEVICE, platformKey, verifierKey });
  const found = await readPairing(parts);
  if (found.state !== "PAIRED") throw new Error("pairing failed");
  const { platform } = found.pairing;
  return new GrantVault({ deviceId: DEVICE, platform, store: parts.store });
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
