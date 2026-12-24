import { ed25519 } from "@noble/curves/ed25519.js";
import { hmac } from "@noble/hashes/hmac.js";
import { sha256 } from "@noble/hashes/sha2.js";
import { bytesToHex, hexToBytes } from "@noble/hashes/utils.js";
import type { HmacSha256 } from "@easylocker/rules";

import type { RandomSource, SignatureVerifier, Signer } from "./ports";

export const SEED_BYTES = 32;

export const toHex = bytesToHex;
export const fromHex = hexToBytes;

export function sha256Hex(message: Uint8Array): string {
  return bytesToHex(sha256(message));
}

export const nobleHmacSha256: HmacSha256 = async (key, message) => hmac(sha256, key, message);

export function ed25519Verifier(publicKey: string): SignatureVerifier {
  return {
    publicKey,
    accepts: (message, signature) => {
      try {
        const [signed, key] = [hexToBytes(signature), hexToBytes(publicKey)];
        return ed25519.verify(signed, message, key, { zip215: false });
      } catch {
        return false;
      }
    },
  };
}

export function ed25519Signer(seed: Uint8Array): Signer {
  return {
    ...ed25519Verifier(bytesToHex(ed25519.getPublicKey(seed))),
    sign: async (message) => bytesToHex(ed25519.sign(message, seed)),
  };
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
