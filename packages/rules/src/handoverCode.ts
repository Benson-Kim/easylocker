import { requireFlag, requireInteger, requireString } from "./checks";
import { InvalidRuleInputError } from "./errors";

export type HmacSha256 = (key: Uint8Array, message: Uint8Array) => Promise<Uint8Array>;

export type VerifyOutcome =
  "ACCEPTED" | "WRONG_CODE" | "ALREADY_USED" | "LOCKED" | "NOT_YET_VALID" | "EXPIRED";
export type KeypadOutcome = "ACCEPTED" | "WRONG_CODE" | "KEYPAD_LOCKED";

export interface GrantTerms {
  readonly grantId: string;
  readonly notBeforeMs: number;
  readonly expiresAtMs: number;
  readonly attemptLimit: number;
}

export interface ArmedGrant {
  readonly terms: GrantTerms;
  readonly verifier: string;
}

/** Never log this: it holds the code. */
export interface CodeEntry {
  readonly code: string;
  readonly phoneSuffix: string | null;
}

export interface GrantUse {
  readonly failedAttempts: number;
  readonly used: boolean;
}

export interface KeypadLimit {
  readonly maxMisses: number;
  readonly lockoutMs: number;
}

/** Everything one device remembers about codes, safe to store as JSON. `uses` is keyed by grant id. */
export interface VerifierState {
  readonly lastSeenMs: number;
  readonly keypadMisses: number;
  readonly keypadLockedUntilMs: number;
  readonly uses: Readonly<Record<string, GrantUse>>;
}

export interface Verification {
  readonly outcome: VerifyOutcome;
  readonly state: VerifierState;
}

export interface KeypadVerification {
  readonly outcome: KeypadOutcome;
  readonly grantId: string | null;
  readonly state: VerifierState;
}

export const MIN_KEY_BYTES = 32;
export const MAX_ATTEMPT_LIMIT = 10;
export const EMPTY_VERIFIER_STATE: VerifierState = {
  lastSeenMs: 0,
  keypadMisses: 0,
  keypadLockedUntilMs: 0,
  uses: {},
};

const DOMAIN = "easylocker/handover-code/v2";
const CODE = /^[0-9]{4,10}$/;
const SUFFIX = /^[0-9]{4}$/;
const GRANT_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const VERIFIER = /^[0-9a-f]{64}$/;
const UNUSED: GrantUse = { failedAttempts: 0, used: false };

export const webCryptoHmacSha256: HmacSha256 = async (key, message) => {
  const { subtle } = globalThis.crypto;
  const algorithm = { name: "HMAC", hash: "SHA-256" };
  const imported = await subtle.importKey("raw", new Uint8Array(key), algorithm, false, ["sign"]);
  return new Uint8Array(await subtle.sign("HMAC", imported, new Uint8Array(message)));
};

function requireKey(deviceKey: Uint8Array): void {
  if (deviceKey.length < MIN_KEY_BYTES) {
    throw new InvalidRuleInputError("the device key is too short");
  }
}

function requireTerms(terms: GrantTerms): void {
  requireString(terms.grantId);
  if (!GRANT_ID.test(terms.grantId)) throw new InvalidRuleInputError("malformed grant id");
  requireInteger(terms.notBeforeMs);
  requireInteger(terms.expiresAtMs, terms.notBeforeMs + 1);
  requireInteger(terms.attemptLimit, 1, MAX_ATTEMPT_LIMIT);
}

function requireGrant(grant: ArmedGrant): void {
  requireTerms(grant.terms);
  requireString(grant.verifier);
  if (!VERIFIER.test(grant.verifier)) throw new InvalidRuleInputError("malformed verifier");
}

function requireEntry(entry: CodeEntry): void {
  requireString(entry.code);
  if (entry.phoneSuffix !== null) requireString(entry.phoneSuffix);
}

function requireState(state: VerifierState): void {
  requireInteger(state.lastSeenMs);
  requireInteger(state.keypadMisses);
  requireInteger(state.keypadLockedUntilMs);
  for (const use of Object.values(state.uses)) {
    requireInteger(use.failedAttempts);
    requireFlag(use.used);
  }
}

function isWellFormed({ code, phoneSuffix }: CodeEntry): boolean {
  return CODE.test(code) && (phoneSuffix === null || SUFFIX.test(phoneSuffix));
}

function toHex(bytes: Uint8Array): string {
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
  deviceKey: Uint8Array,
  terms: GrantTerms,
  entry: CodeEntry,
): Promise<string> {
  const message = [
    DOMAIN,
    terms.grantId,
    terms.notBeforeMs,
    terms.expiresAtMs,
    terms.attemptLimit,
    entry.phoneSuffix ?? "",
    entry.code,
  ].join("\n");
  return toHex(await hmac(deviceKey, new TextEncoder().encode(message)));
}

async function matches(
  hmac: HmacSha256,
  deviceKey: Uint8Array,
  grant: ArmedGrant,
  entry: CodeEntry,
): Promise<boolean> {
  if (!isWellFormed(entry)) return false;
  return equalInConstantTime(await mac(hmac, deviceKey, grant.terms, entry), grant.verifier);
}

function seenAt(state: VerifierState, nowMs: number): VerifierState {
  requireState(state);
  requireInteger(nowMs);
  return { ...state, lastSeenMs: Math.max(nowMs, state.lastSeenMs) };
}

function useOf(state: VerifierState, grantId: string): GrantUse {
  return state.uses[grantId] ?? UNUSED;
}

function withUse(state: VerifierState, grantId: string, change: Partial<GrantUse>): VerifierState {
  const use = { ...useOf(state, grantId), ...change };
  return { ...state, uses: { ...state.uses, [grantId]: use } };
}

function withKeypadMiss(state: VerifierState, limit: KeypadLimit): VerifierState {
  const keypadMisses = state.keypadMisses + 1;
  if (keypadMisses < limit.maxMisses) return { ...state, keypadMisses };
  return {
    ...state,
    keypadMisses: 0,
    keypadLockedUntilMs: state.lastSeenMs + limit.lockoutMs,
  };
}

function refusalFor(state: VerifierState, terms: GrantTerms): VerifyOutcome | null {
  const use = useOf(state, terms.grantId);
  if (use.used) return "ALREADY_USED";
  if (use.failedAttempts >= terms.attemptLimit) return "LOCKED";
  if (state.lastSeenMs < terms.notBeforeMs) return "NOT_YET_VALID";
  if (state.lastSeenMs >= terms.expiresAtMs) return "EXPIRED";
  return null;
}

export async function makeVerifier(
  deviceKey: Uint8Array,
  terms: GrantTerms,
  entry: CodeEntry,
  hmac: HmacSha256 = webCryptoHmacSha256,
): Promise<string> {
  requireKey(deviceKey);
  requireTerms(terms);
  requireEntry(entry);
  if (!isWellFormed(entry)) {
    throw new InvalidRuleInputError("malformed code or phone suffix");
  }
  return mac(hmac, deviceKey, terms, entry);
}

/**
 * Check an entry for a parcel already identified, for example by scanning its label.
 *
 * Persist the returned state durably before showing the outcome or opening a door, and never run
 * two checks from the same state. `HandoverCodeChecker` does both.
 */
export async function verifyHandoverCode(
  deviceKey: Uint8Array,
  grant: ArmedGrant,
  entry: CodeEntry,
  state: VerifierState,
  nowMs: number,
  hmac: HmacSha256 = webCryptoHmacSha256,
): Promise<Verification> {
  requireKey(deviceKey);
  requireGrant(grant);
  requireEntry(entry);
  const seen = seenAt(state, nowMs);
  const { grantId } = grant.terms;
  const refusal = refusalFor(seen, grant.terms);
  if (refusal !== null) return { outcome: refusal, state: seen };
  if (await matches(hmac, deviceKey, grant, entry)) {
    return { outcome: "ACCEPTED", state: withUse(seen, grantId, { used: true }) };
  }
  const failedAttempts = useOf(seen, grantId).failedAttempts + 1;
  return { outcome: "WRONG_CODE", state: withUse(seen, grantId, { failedAttempts }) };
}

/**
 * Find which armed grant an entry opens when nothing says which parcel it is for.
 *
 * A miss counts against the keypad and never against a grant. The same duties to persist and to
 * run one check at a time apply.
 */
export async function verifyKeypadEntry(
  deviceKey: Uint8Array,
  grants: readonly ArmedGrant[],
  entry: CodeEntry,
  state: VerifierState,
  nowMs: number,
  limit: KeypadLimit,
  hmac: HmacSha256 = webCryptoHmacSha256,
): Promise<KeypadVerification> {
  requireKey(deviceKey);
  grants.forEach(requireGrant);
  requireEntry(entry);
  requireInteger(limit.maxMisses, 1);
  requireInteger(limit.lockoutMs, 1);
  if (new Set(grants.map(({ terms }) => terms.grantId)).size !== grants.length) {
    throw new InvalidRuleInputError("a grant is listed twice");
  }
  const seen = seenAt(state, nowMs);
  if (seen.lastSeenMs < seen.keypadLockedUntilMs) {
    return { outcome: "KEYPAD_LOCKED", grantId: null, state: seen };
  }
  const live = grants.filter(({ terms }) => refusalFor(seen, terms) === null);
  const results = await Promise.all(live.map((grant) => matches(hmac, deviceKey, grant, entry)));
  const matching = live.find((_, index) => results[index] === true);
  if (matching === undefined) {
    return { outcome: "WRONG_CODE", grantId: null, state: withKeypadMiss(seen, limit) };
  }
  const { grantId } = matching.terms;
  const accepted = { ...withUse(seen, grantId, { used: true }), keypadMisses: 0 };
  return { outcome: "ACCEPTED", grantId, state: accepted };
}
