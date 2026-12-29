import { createPrivateKey, createPublicKey, sign, verify } from "node:crypto";

const PRIVATE_PREFIX = Buffer.from("302e020100300506032b657004220420", "hex");
const PUBLIC_PREFIX = Buffer.from("302a300506032b6570032100", "hex");

function privateKey(seed: Uint8Array) {
  const key = Buffer.concat([PRIVATE_PREFIX, seed]);
  return createPrivateKey({ key, format: "der", type: "pkcs8" });
}

/**
 * Stands in for the JavaScript library in tests that sign hundreds of times. The wire tests run the
 * real one against the simulator's signatures.
 */
export const ed25519 = {
  getPublicKey: (seed: Uint8Array) =>
    new Uint8Array(
      createPublicKey(privateKey(seed)).export({ format: "der", type: "spki" }).subarray(-32),
    ),
  sign: (message: Uint8Array, seed: Uint8Array) =>
    new Uint8Array(sign(null, message, privateKey(seed))),
  verify: (signature: Uint8Array, message: Uint8Array, publicKey: Uint8Array) => {
    const key = Buffer.concat([PUBLIC_PREFIX, publicKey]);
    return verify(null, message, createPublicKey({ key, format: "der", type: "spki" }), signature);
  },
};
