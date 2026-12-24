import { InvalidRuleInputError } from "./errors";

export type Bytes = Uint8Array<ArrayBuffer>;
export type HmacSha256 = (key: Bytes, message: Bytes) => Promise<Bytes>;

export type VerifyOutcome =
  "ACCEPTED" | "WRONG_CODE" | "ALREADY_USED" | "LOCKED" | "NOT_YET_VALID" | "EXPIRED";

export interface ArmedGrant {
  readonly grantId: string;
  readonly verifier: string;
  readonly notBeforeMs: number;
  readonly expiresAtMs: number;
  readonly attemptLimit: number;
}

export interface CodeEntry {
  readonly code: string;
  readonly phoneSuffix: string | null;
}

export interface VerifierState {
  readonly failedAttempts: number;
  readonly usedGrantIds: ReadonlySet<string>;
}

export interface Verification {
  readonly outcome: VerifyOutcome;
  readonly state: VerifierState;
}

export const MIN_KEY_BYTES = 32;

const DOMAIN = "easylocker/handover-code/v1";
const CODE = /^[0-9]{4,10}$/;
const SUFFIX = /^[0-9]{4}$/;
const GRANT_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const VERIFIER = /^[0-9a-f]{64}$/;

export const webCryptoHmacSha256: HmacSha256 = async (key, message) => {
  const algorithm = { name: "HMAC", hash: "SHA-256" };
  const imported = await globalThis.crypto.subtle.importKey("raw", key, algorithm, false, ["sign"]);
  return new Uint8Array(await globalThis.crypto.subtle.sign("HMAC", imported, message));
};

function requireKey(deviceKey: Bytes): void {
  if (deviceKey.length < MIN_KEY_BYTES) {
    throw new InvalidRuleInputError("the device key is too short");
  }
}

function requireGrant(grant: ArmedGrant): void {
  if (!GRANT_ID.test(grant.grantId) || !VERIFIER.test(grant.verifier)) {
    throw new InvalidRuleInputError("malformed grant");
  }
  if (grant.attemptLimit < 1 || grant.expiresAtMs <= grant.notBeforeMs) {
    throw new InvalidRuleInputError("malformed grant limits");
  }
}

function isWellFormed({ code, phoneSuffix }: CodeEntry): boolean {
  return CODE.test(code) && (phoneSuffix === null || SUFFIX.test(phoneSuffix));
}

function toHex(bytes: Bytes): string {
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

function equalInConstantTime(a: string, b: string): boolean {
  let difference = a.length ^ b.length;
  for (let index = 0; index < a.length; index += 1) {
    difference |= a.charCodeAt(index) ^ b.charCodeAt(index);
  }
  return difference === 0;
}

async function mac(
  hmac: HmacSha256,
  deviceKey: Bytes,
  grantId: string,
  entry: CodeEntry,
): Promise<string> {
  const message = [DOMAIN, grantId, entry.phoneSuffix ?? "", entry.code].join("\n");
  return toHex(await hmac(deviceKey, new TextEncoder().encode(message)));
}

export async function makeVerifier(
  deviceKey: Bytes,
  grantId: string,
  entry: CodeEntry,
  hmac: HmacSha256 = webCryptoHmacSha256,
): Promise<string> {
  requireKey(deviceKey);
  if (!GRANT_ID.test(grantId) || !isWellFormed(entry)) {
    throw new InvalidRuleInputError("malformed grant id, code or phone suffix");
  }
  return mac(hmac, deviceKey, grantId, entry);
}

function refusalFor(grant: ArmedGrant, state: VerifierState, nowMs: number): VerifyOutcome | null {
  if (state.usedGrantIds.has(grant.grantId)) return "ALREADY_USED";
  if (state.failedAttempts >= grant.attemptLimit) return "LOCKED";
  if (nowMs < grant.notBeforeMs) return "NOT_YET_VALID";
  if (nowMs >= grant.expiresAtMs) return "EXPIRED";
  return null;
}

/**
 * Persist the returned state durably before showing the outcome or opening a door. Run one
 * verification at a time per device: two overlapping calls would start from the same state.
 */
export async function verifyHandoverCode(
  deviceKey: Bytes,
  grant: ArmedGrant,
  entry: CodeEntry,
  state: VerifierState,
  nowMs: number,
  hmac: HmacSha256 = webCryptoHmacSha256,
): Promise<Verification> {
  requireKey(deviceKey);
  requireGrant(grant);
  const refusal = refusalFor(grant, state, nowMs);
  if (refusal !== null) return { outcome: refusal, state };
  if (
    isWellFormed(entry) &&
    equalInConstantTime(await mac(hmac, deviceKey, grant.grantId, entry), grant.verifier)
  ) {
    const usedGrantIds = new Set([...state.usedGrantIds, grant.grantId]);
    return { outcome: "ACCEPTED", state: { ...state, usedGrantIds } };
  }
  return { outcome: "WRONG_CODE", state: { ...state, failedAttempts: state.failedAttempts + 1 } };
}
