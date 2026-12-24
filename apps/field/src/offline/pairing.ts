import {
  ALGORITHMS,
  fromHex,
  isPublicKeyText,
  SEED_BYTES,
  signerOf,
  toHex,
  verifierOf,
} from "./crypto";
import { OfflineError } from "./errors";
import { createLog, readQueue } from "./eventLog";
import type {
  DurableStore,
  PublicKey,
  RandomSource,
  SecureKeyStore,
  SignatureVerifier,
  Signer,
} from "./ports";
import { type Check, hasExactly, HEX_32_BYTES, isOneOf, isText, matches } from "./wire/shape";

const SIGNING_SEED = "signing_seed";
const PAIRING = "pairing";
const SIGNING_ALGORITHM = "ed25519";

/** What the server returns when it registers the device's public key. */
export interface Registration {
  readonly deviceId: string;
  /** Checks every grant batch. It is fixed here, so a batch cannot name its own key. */
  readonly platformKey: PublicKey;
  /** Hexadecimal. A random secret for this device, unrelated to the signing key. */
  readonly verifierKey: string;
}

export interface Pairing {
  readonly deviceId: string;
  readonly platform: SignatureVerifier;
  readonly verifierKey: Uint8Array;
  readonly signer: Signer;
}

export interface PairingOptions {
  readonly keys: SecureKeyStore;
  readonly store: DurableStore;
}

const hasKeyShape = hasExactly({ alg: isOneOf(...ALGORITHMS), publicKey: isText });

const isPublicKey: Check = (value) => {
  if (!hasKeyShape(value)) return false;
  const { alg, publicKey } = value as PublicKey;
  return isPublicKeyText(alg, publicKey);
};

const isRegistration = hasExactly({
  deviceId: isText,
  platformKey: isPublicKey,
  verifierKey: matches(HEX_32_BYTES),
});

async function readSigner(keys: SecureKeyStore): Promise<Signer | null> {
  const seed = await keys.read(SIGNING_SEED);
  return seed === null ? null : signerOf(SIGNING_ALGORITHM, fromHex(seed));
}

function registeredForm({ alg, publicKey }: PublicKey): PublicKey {
  return { alg, publicKey };
}

/** Create the signing key, or find the one an interrupted pairing left. Returns the public key. */
export async function beginPairing(keys: SecureKeyStore, random: RandomSource): Promise<PublicKey> {
  if ((await keys.read(PAIRING)) !== null) {
    throw new OfflineError("ALREADY_PAIRED", "this device is already paired");
  }
  const existing = await readSigner(keys);
  if (existing !== null) return registeredForm(existing);
  const seed = random.bytes(SEED_BYTES);
  await keys.write(SIGNING_SEED, toHex(seed));
  return registeredForm(signerOf(SIGNING_ALGORITHM, seed));
}

/**
 * The log comes first and the pairing last. Then a pairing without a log always means that the
 * storage was lost, and never that pairing was interrupted.
 */
export async function completePairing(
  { keys, store }: PairingOptions,
  registration: Registration,
): Promise<void> {
  const signer = await readSigner(keys);
  if (signer === null || !isRegistration(registration)) {
    throw new OfflineError("NOT_PAIRED", "pairing was not started or the registration is unusable");
  }
  if ((await keys.read(PAIRING)) !== null) {
    throw new OfflineError("ALREADY_PAIRED", "this device is already paired");
  }
  const { deviceId } = registration;
  await store.transaction((tx) => createLog(tx, { deviceId, publicKey: signer.publicKey }));
  await keys.write(PAIRING, JSON.stringify(registration));
}

export async function loadPairing(keys: SecureKeyStore): Promise<Pairing | null> {
  const stored = await keys.read(PAIRING);
  const signer = await readSigner(keys);
  if (stored === null || signer === null) return null;
  const { deviceId, platformKey, verifierKey } = JSON.parse(stored) as Registration;
  const platform = verifierOf(platformKey);
  return { deviceId, platform, verifierKey: fromHex(verifierKey), signer };
}

/**
 * Erase the log and the keys. Refused while events are unsent, unless the caller names exactly how
 * many hand-overs will be lost.
 */
export async function unpair(
  { keys, store }: PairingOptions,
  discard: { readonly unsentEvents: number } = { unsentEvents: 0 },
): Promise<void> {
  await store.transaction(async (tx) => {
    const { pendingCount } = await readQueue(tx);
    if (pendingCount !== discard.unsentEvents) {
      throw new OfflineError("UNSENT_EVENTS", `${pendingCount} events are not on the server yet`);
    }
    await tx.clear();
  });
  await keys.remove(PAIRING);
  await keys.remove(SIGNING_SEED);
}
