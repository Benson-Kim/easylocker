import { makeVerifier } from "@easylocker/rules";

import { fromHex, nobleHmacSha256, signerOf } from "../../src/offline/crypto";
import { seedOf } from "../../src/offline/testing/fakes";
import type { GrantRecord } from "../../src/offline/wire/grantBatch";
import type { HolderRef } from "../../src/offline/wire/holder";

export const DIGITS = "4471";
export const CODE = "482915";
export const PLATFORM = signerOf("ed25519", seedOf(8));
export const SELLER: HolderRef = { kind: "SELLER", id: "seller-1" };

export type SamplePurpose = "COLLECT" | "HANDOVER" | "RETURN";

/** A code that every sample parcel answers to, for the person who holds or takes it. */
export async function sampleGrant(wanted: {
  readonly number: number;
  readonly purpose: SamplePurpose;
  readonly parcelId: string;
  readonly me: HolderRef;
  readonly verifierKey: string;
  readonly fromMs: number;
  readonly untilMs: number;
}): Promise<GrantRecord> {
  const { number, purpose, parcelId, me } = wanted;
  const grantId = `00000000-0000-4000-8000-${String(number).padStart(12, "0")}`;
  const terms = {
    grantId,
    notBeforeMs: wanted.fromMs,
    expiresAtMs: wanted.untilMs,
    attemptLimit: 5,
  };
  const entry = { code: CODE, phoneSuffix: purpose === "HANDOVER" ? DIGITS : null };
  const [from, to]: readonly [HolderRef, HolderRef] =
    purpose === "COLLECT"
      ? [SELLER, me]
      : [me, purpose === "RETURN" ? SELLER : { kind: "RECIPIENT", id: parcelId }];
  return {
    grant_id: grantId,
    verifier: await makeVerifier(fromHex(wanted.verifierKey), terms, entry, nobleHmacSha256),
    purpose,
    not_before_ms: terms.notBeforeMs,
    expires_at_ms: terms.expiresAtMs,
    attempt_limit: terms.attemptLimit,
    parcel_id: parcelId,
    leg_id: `leg-${parcelId}`,
    handover_id: `handover-${number}`,
    from_holder: from,
    to_holder: to,
    compartment_id: null,
  };
}
