import { ed25519 } from "@noble/curves/ed25519.js";
import { p256 } from "@noble/curves/nist.js";
import { hmac } from "@noble/hashes/hmac.js";
import { sha256 } from "@noble/hashes/sha2.js";
import { bytesToHex, hexToBytes } from "@noble/hashes/utils.js";
import type { HmacSha256 } from "@easylocker/rules";

import { OfflineError } from "./errors";
import type {
  Algorithm,
  PublicKey,
  RandomSource,
  SignatureVerifier,
  Signer,
  SigningKey,
} from "./ports";

export const SEED_BYTES = 32;
const KEY_ID_LENGTH = 32;

export const toHex = bytesToHex;
export const fromHex = hexToBytes;

export function sha256Hex(message: Uint8Array): string {
  return bytesToHex(sha256(message));
}

export const nobleHmacSha256: HmacSha256 = async (key, message) => hmac(sha256, key, message);

/** Android returns DER with `s` high or low. The wire format is `r` and `s` with `s` low. */
function wireFormOfDer(der: Uint8Array): Uint8Array {
  const { r, s } = p256.Signature.fromBytes(der, "der");
  const signature = new p256.Signature(r, s);
  const low = signature.hasHighS() ? new p256.Signature(r, p256.Point.Fn.neg(s)) : signature;
  return low.toBytes("compact");
}

/** One algorithm. `sign` returns what a `SigningKey` does; `verify` takes the 64 wire bytes. */
interface Scheme {
  readonly publicKeyText: RegExp;
  publicKeyOf(secret: Uint8Array): Uint8Array;
  sign(message: Uint8Array, secret: Uint8Array): Uint8Array;
  wireForm(signature: Uint8Array): Uint8Array;
  verify(signature: Uint8Array, message: Uint8Array, publicKey: Uint8Array): boolean;
}

const SCHEMES: Readonly<Record<Algorithm, Scheme>> = {
  ed25519: {
    publicKeyText: /^[0-9a-f]{64}$/,
    publicKeyOf: (secret) => ed25519.getPublicKey(secret),
    sign: (message, secret) => ed25519.sign(message, secret),
    wireForm: (signature) => signature,
    verify: (signature, message, publicKey) =>
      ed25519.verify(signature, message, publicKey, { zip215: false }),
  },
  p256: {
    publicKeyText: /^04[0-9a-f]{128}$/,
    publicKeyOf: (secret) => p256.getPublicKey(secret, false),
    sign: (message, secret) => p256.sign(message, secret, { lowS: true, format: "der" }),
    wireForm: wireFormOfDer,
    verify: (signature, message, publicKey) =>
      p256.verify(signature, message, publicKey, { lowS: true }),
  },
};

export const ALGORITHMS = Object.keys(SCHEMES) as readonly Algorithm[];

export function isPublicKeyText(alg: Algorithm, publicKey: string): boolean {
  return SCHEMES[alg].publicKeyText.test(publicKey);
}

export function verifierOf({ alg, publicKey }: PublicKey): SignatureVerifier {
  if (!isPublicKeyText(alg, publicKey)) {
    throw new OfflineError("BAD_KEY", "a public key does not have the form its algorithm needs");
  }
  const key = hexToBytes(publicKey);
  return {
    alg,
    publicKey,
    keyId: sha256Hex(key).slice(0, KEY_ID_LENGTH),
    accepts: (message, signature) => {
      try {
        return SCHEMES[alg].verify(hexToBytes(signature), message, key);
      } catch {
        return false;
      }
    },
  };
}

/** Signs in software with a secret held in memory. */
export function softwareKey(alg: Algorithm, secret: Uint8Array): SigningKey {
  const scheme = SCHEMES[alg];
  return {
    alg,
    publicKey: bytesToHex(scheme.publicKeyOf(secret)),
    protection: "APP_MEMORY",
    sign: async (message) => scheme.sign(message, secret),
  };
}

/** The only place where a key's own signature form becomes the wire form. */
export function signerFrom(key: SigningKey): Signer {
  const { wireForm } = SCHEMES[key.alg];
  return {
    ...verifierOf(key),
    sign: async (message) => {
      const signature = await key.sign(message);
      try {
        return bytesToHex(wireForm(signature));
      } catch {
        throw new OfflineError("SIGNING_FAILED", "the key returned something that is no signature");
      }
    },
  };
}

export function signerOf(alg: Algorithm, secret: Uint8Array): Signer {
  return signerFrom(softwareKey(alg, secret));
}

/** A version 4 UUID, for idempotency keys and batch ids. */
export function newId(random: RandomSource): string {
  const bytes = random.bytes(16);
  bytes[6] = ((bytes[6] ?? 0) & 0x0f) | 0x40;
  bytes[8] = ((bytes[8] ?? 0) & 0x3f) | 0x80;
  const hex = bytesToHex(bytes);
  return [
    hex.slice(0, 8),
    hex.slice(8, 12),
    hex.slice(12, 16),
    hex.slice(16, 20),
    hex.slice(20),
  ].join("-");
}
