import type { ArmedGrant, GrantPurpose } from "@easylocker/rules";

import type { SignatureVerifier, Signer } from "../ports";
import { isMessageSignedBy, isSignedMessage, type Signed, signMessage } from "./envelope";
import { type HolderRef, isHolder } from "./holder";
import {
  type Check,
  hasExactly,
  HEX_32_BYTES,
  isListOf,
  isOneOf,
  isText,
  isWhole,
  matches,
  orNull,
} from "./shape";

const GRANT_BATCH_DOMAIN = "easylocker/grant-batch/v1";
const GRANT_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;

/** A code's verifier and the hand-off it allows. The code itself is never here. */
export type GrantRecord = {
  readonly grant_id: string;
  readonly verifier: string;
  readonly purpose: GrantPurpose;
  readonly not_before_ms: number;
  readonly expires_at_ms: number;
  readonly attempt_limit: number;
  readonly parcel_id: string;
  readonly leg_id: string | null;
  readonly handover_id: string;
  readonly from_holder: HolderRef;
  readonly to_holder: HolderRef;
  readonly compartment_id: string | null;
};

export type GrantBatchBody = {
  readonly device_id: string;
  readonly batch_sequence: number;
  readonly arm: readonly GrantRecord[];
  readonly revoke: readonly string[];
};

export type GrantBatch = Signed<GrantBatchBody>;

const hasGrantShape = hasExactly({
  grant_id: matches(GRANT_ID),
  verifier: matches(HEX_32_BYTES),
  purpose: isOneOf("COLLECT", "TRANSFER", "DEPOSIT", "HANDOVER", "RETURN", "SERVICE"),
  not_before_ms: isWhole(0),
  expires_at_ms: isWhole(1),
  attempt_limit: isWhole(1, 10),
  parcel_id: isText,
  leg_id: orNull(isText),
  handover_id: isText,
  from_holder: isHolder,
  to_holder: isHolder,
  compartment_id: orNull(isText),
});

const isGrant: Check = (value) => {
  if (!hasGrantShape(value)) return false;
  const grant = value as GrantRecord;
  return grant.expires_at_ms > grant.not_before_ms;
};

const isBatch = isSignedMessage({
  device_id: isText,
  batch_sequence: isWhole(1),
  arm: isListOf(isGrant),
  revoke: isListOf(matches(GRANT_ID)),
});

export function signGrantBatch(body: GrantBatchBody, platform: Signer): Promise<GrantBatch> {
  return signMessage(GRANT_BATCH_DOMAIN, body, platform);
}

export function parseGrantBatch(value: unknown): GrantBatch | null {
  return isBatch(value) ? (value as GrantBatch) : null;
}

export function isGrantBatchSignedBy(batch: GrantBatch, verifier: SignatureVerifier): boolean {
  return isMessageSignedBy(GRANT_BATCH_DOMAIN, batch, verifier);
}

export function toArmedGrant(grant: GrantRecord): ArmedGrant {
  return {
    terms: {
      grantId: grant.grant_id,
      notBeforeMs: grant.not_before_ms,
      expiresAtMs: grant.expires_at_ms,
      attemptLimit: grant.attempt_limit,
    },
    verifier: grant.verifier,
  };
}
