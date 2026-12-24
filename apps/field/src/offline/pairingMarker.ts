import { ALGORITHMS } from "./crypto";
import type { Algorithm, KeyProtection, TextFile } from "./ports";
import { hasExactly, isOneOf, isText, isWhole, matches } from "./wire/shape";

const PROTECTIONS: Readonly<Record<KeyProtection, true>> = {
  STRONGBOX: true,
  TEE: true,
  SECURE_HARDWARE: true,
  KEYSTORE_SOFTWARE: true,
  APP_MEMORY: true,
};

export interface DeviceKey {
  readonly deviceId: string;
  readonly keyId: string;
  readonly alg: Algorithm;
}

export interface PairedDevice extends DeviceKey {
  /** What the phone said about the key when it was made. A claim, not proof. */
  readonly claimedProtection: KeyProtection;
  /** By the clock of this phone. */
  readonly pairedAtMs: number;
}

/** An unreadable marker still shows that this phone was paired once. */
export type MarkerReading = PairedDevice | "NONE" | "UNREADABLE";

export const isPairedDevice = hasExactly({
  deviceId: isText,
  keyId: matches(/^[0-9a-f]{32}$/),
  alg: isOneOf(...ALGORITHMS),
  claimedProtection: isOneOf(...Object.keys(PROTECTIONS)),
  pairedAtMs: isWhole(0),
});

export async function readMarker(file: TextFile): Promise<MarkerReading> {
  try {
    const text = await file.read();
    if (text === null) return "NONE";
    const device: unknown = JSON.parse(text);
    return isPairedDevice(device) ? (device as PairedDevice) : "UNREADABLE";
  } catch {
    return "UNREADABLE";
  }
}

export function writeMarker(file: TextFile, device: PairedDevice): Promise<void> {
  return file.write(JSON.stringify(device));
}
