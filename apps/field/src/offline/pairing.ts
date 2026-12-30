import { ALGORITHMS, fromHex, isPublicKeyText, signerFrom, verifierOf } from "./crypto";
import { OfflineError } from "./errors";
import {
  createLog,
  type Discard,
  DISCARD_NOTHING,
  readLogOwner,
  readQueue,
  requireDiscardable,
} from "./eventLog";
import {
  type DeviceKey,
  isPairedDevice,
  type MarkerReading,
  type PairedDevice,
  readMarker,
  writeMarker,
} from "./pairingMarker";
import type {
  Clock,
  DurableStore,
  KeyProtection,
  PublicKey,
  SecureKeyStore,
  SignatureVerifier,
  Signer,
  SigningKey,
  SigningKeys,
  TextFile,
} from "./ports";
import { signedProperly } from "./signing";
import { isMessageSignedBy, signMessage } from "./wire/envelope";
import { type Check, hasExactly, HEX_32_BYTES, isOneOf, isText, matches } from "./wire/shape";

const PAIRING = "pairing";
const KEY_TEST = "easylocker-field/key-test/v1";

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

/** The old device record that the server has to retire. */
export interface Replacement extends DeviceKey {
  readonly reason: "KEY_LOST";
  /** The last number the old log reached, or null when that log is gone. */
  readonly lastSequence: number | null;
}

/** What the phone sends to be registered. */
export interface PairingRequest {
  readonly key: PublicKey;
  /** The phone's own word. Only an attestation checked by the server is evidence. */
  readonly claimedProtection: KeyProtection;
  readonly replaces: Replacement | null;
}

export type PairingState =
  | { readonly state: "PAIRED"; readonly pairing: Pairing }
  | { readonly state: "NEVER_PAIRED" }
  /** The secrets are gone. `previous` is null when nothing says which device this was. */
  | { readonly state: "LOST"; readonly previous: DeviceKey | null };

export interface PairingParts {
  readonly keys: SecureKeyStore;
  readonly signingKeys: SigningKeys;
  readonly marker: TextFile;
  readonly store: DurableStore;
  readonly clock: Clock;
}

interface StoredPairing {
  readonly registration: Registration;
  readonly device: PairedDevice;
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

const isStoredPairing = hasExactly({ registration: isRegistration, device: isPairedDevice });

async function readStoredPairing(keys: SecureKeyStore): Promise<StoredPairing | null> {
  const text = await keys.read(PAIRING);
  try {
    const stored: unknown = JSON.parse(text ?? "null");
    return isStoredPairing(stored) ? (stored as StoredPairing) : null;
  } catch {
    return null;
  }
}

function keyIdOf(key: PublicKey): string {
  return verifierOf(key).keyId;
}

/** Tells a phone that lost its secrets from one that never had any. Restores a missing marker. */
export async function readPairing(parts: PairingParts): Promise<PairingState> {
  const marker = await readMarker(parts.marker);
  const stored = await readStoredPairing(parts.keys);
  const key = await parts.signingKeys.find();
  if (stored !== null && key !== null && keyIdOf(key) === stored.device.keyId) {
    await restoreMarker(parts.marker, marker, stored.device);
    const { deviceId, platformKey, verifierKey } = stored.registration;
    const platform = verifierOf(platformKey);
    const signer = signerFrom(key);
    return {
      state: "PAIRED",
      pairing: { deviceId, platform, verifierKey: fromHex(verifierKey), signer },
    };
  }
  const previous =
    typeof marker === "string" ? (stored?.device ?? (await ownerOfEvents(parts.store))) : marker;
  const wasPaired = marker !== "NONE" || previous !== null;
  return wasPaired ? { state: "LOST", previous } : { state: "NEVER_PAIRED" };
}

/** A full disk must not stop a phone that holds all its keys, so this may fail until next time. */
async function restoreMarker(
  file: TextFile,
  marker: MarkerReading,
  device: PairedDevice,
): Promise<void> {
  if (typeof marker !== "string" && marker.keyId === device.keyId) return;
  await writeMarker(file, device).catch(() => undefined);
}

/** An empty log proves nothing: an interrupted first pairing leaves one. */
function ownerOfEvents(store: DurableStore): Promise<DeviceKey | null> {
  return store.transaction(async (tx) => {
    const owner = await readLogOwner(tx);
    if (owner === null || (await readQueue(tx)).lastSequence === 0) return null;
    const { deviceId, key } = owner;
    return { deviceId, keyId: keyIdOf(key), alg: key.alg };
  });
}

function requireUnpaired(state: PairingState): DeviceKey | null {
  if (state.state === "PAIRED") {
    throw new OfflineError("ALREADY_PAIRED", "this device is already paired");
  }
  return state.state === "LOST" ? state.previous : null;
}

/** A key made for the pairing that is under way, never the one that belonged to the old device. */
async function findNewKey(
  signingKeys: SigningKeys,
  previous: DeviceKey | null,
): Promise<SigningKey | null> {
  const key = await signingKeys.find();
  return key !== null && keyIdOf(key) !== previous?.keyId ? key : null;
}

async function requireWorkingKey(key: SigningKey): Promise<void> {
  const signer = signerFrom(key);
  await signedProperly(
    () => signMessage(KEY_TEST, {}, signer),
    (message) => isMessageSignedBy(KEY_TEST, message, signer),
  );
}

async function replacementOf(
  store: DurableStore,
  previous: DeviceKey,
  discard: Discard,
): Promise<Replacement> {
  return store.transaction(async (tx) => {
    await requireDiscardable(tx, discard);
    const isItsLog = (await readLogOwner(tx))?.deviceId === previous.deviceId;
    const lastSequence = isItsLog ? (await readQueue(tx)).lastSequence : null;
    return { ...previous, reason: "KEY_LOST", lastSequence };
  });
}

/**
 * Create the signing key, or find the one an interrupted pairing left. After a loss the key is
 * always a new one, and nothing starts while the old device's events are unsent.
 */
export async function beginPairing(
  parts: PairingParts,
  discard = DISCARD_NOTHING,
): Promise<PairingRequest> {
  const { store, signingKeys } = parts;
  const previous = requireUnpaired(await readPairing(parts));
  const replaces = previous && (await replacementOf(store, previous, discard));
  const key = (await findNewKey(signingKeys, previous)) ?? (await signingKeys.create());
  await requireWorkingKey(key);
  const { alg, publicKey, protection } = key;
  return { key: { alg, publicKey }, claimedProtection: protection, replaces };
}

/**
 * The log comes first and the pairing after it. Then a pairing without a log always means that the
 * storage was lost, and never that pairing was interrupted.
 */
export async function completePairing(
  parts: PairingParts,
  registration: Registration,
  discard = DISCARD_NOTHING,
): Promise<void> {
  const { keys, marker, store, clock } = parts;
  const previous = requireUnpaired(await readPairing(parts));
  const key = await findNewKey(parts.signingKeys, previous);
  if (key === null || !isRegistration(registration)) {
    throw new OfflineError("NOT_PAIRED", "pairing was not started or the registration is unusable");
  }
  const { deviceId } = registration;
  if (deviceId === previous?.deviceId) {
    throw new OfflineError("DEVICE_ID_REUSED", "a new key needs a new device record");
  }
  const { alg, publicKey, protection } = key;
  const device: PairedDevice = {
    deviceId,
    keyId: keyIdOf(key),
    alg,
    claimedProtection: protection,
    pairedAtMs: clock.nowMs(),
  };
  await store.transaction((tx) => createLog(tx, { deviceId, publicKey }, discard));
  await keys.write(PAIRING, JSON.stringify({ registration, device } satisfies StoredPairing));
  await writeMarker(marker, device);
}

/**
 * Erase the log, the marker and the keys. Refused while events are unsent, unless the caller names
 * exactly how many hand-overs will be lost. The marker goes before the keys, so that an
 * interruption never looks like a loss.
 */
export async function unpair(parts: PairingParts, discard = DISCARD_NOTHING): Promise<void> {
  const { keys, marker, signingKeys, store } = parts;
  await store.transaction(async (tx) => {
    await requireDiscardable(tx, discard);
    await tx.clear();
  });
  await marker.remove();
  await keys.remove(PAIRING);
  await signingKeys.remove();
}
