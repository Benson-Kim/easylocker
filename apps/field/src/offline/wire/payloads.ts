import type { VerifyOutcome } from "@easylocker/rules";

import { type HolderRef, isHolder } from "./holder";
import {
  type Check,
  hasExactly,
  HEX_32_BYTES,
  isFlag,
  isListOf,
  isOneOf,
  isText,
  isWhole,
  matches,
  orNull,
} from "./shape";

export type Position = {
  readonly lat_e7: number;
  readonly lon_e7: number;
  readonly accuracy_m: number;
};

export type Evidence = { readonly kind: "PHOTO" | "SIGNATURE"; readonly sha256: string };

/** Supporting facts about where and how a movement happened. Never a reason to refuse one. */
export type Circumstances = {
  readonly position: Position | null;
  readonly distance_to_place_m: number | null;
  readonly evidence_refs: readonly Evidence[];
};

export const NO_CIRCUMSTANCES: Circumstances = {
  position: null,
  distance_to_place_m: null,
  evidence_refs: [],
};

export type Movement = Circumstances & {
  readonly parcel_id: string;
  readonly leg_id: string | null;
  readonly from_holder: HolderRef;
  readonly to_holder: HolderRef;
  readonly handover_id: string;
  readonly grant_id: string | null;
};

export interface Payloads {
  COLLECT: Movement;
  TRANSFER: Movement;
  HANDOVER: Movement;
  RETURN: Movement;
  RETURN_HANDOVER: Movement;
  PUT_BACK: Movement & { readonly item_inside: true };
  /** `approval_id` names what two people approved in their own sessions, never the people. */
  TAKE_CUSTODY: Movement & { readonly approval_id: string; readonly reason: string };
  MANUAL: Movement & {
    /** The time on the paper. The event's own time is when it was keyed in. */
    readonly stated_at_ms: number;
    readonly keyed_by: string;
    readonly paper_code: string | null;
  };
  ATTEMPT_FAILED: {
    readonly parcel_id: string;
    readonly leg_id: string | null;
    readonly reason: "NOT_FOUND" | "NOT_ANSWERING" | "REFUSED" | "UNSAFE" | "CLOSED";
  };
  /** What the recipient said, as evidence. Only the seller can confirm a payment. */
  PAYMENT_CLAIMED: { readonly parcel_id: string };
  CODE_REJECTED: {
    readonly reason: Exclude<VerifyOutcome, "ACCEPTED">;
    readonly grant_id: string | null;
  };
  HEARTBEAT: {
    readonly battery_pct: number;
    readonly mains: boolean;
    readonly unsynced: number;
    readonly booted: boolean;
    readonly open_compartment_ids: readonly string[];
  };
}

/** What a phone or a desk writes. Door and lock events belong to the locker controller. */
export type FieldEventKind = keyof Payloads;

const isEvidence = hasExactly({
  kind: isOneOf("PHOTO", "SIGNATURE"),
  sha256: matches(HEX_32_BYTES),
});

const isPosition = hasExactly({
  lat_e7: isWhole(-900_000_000, 900_000_000),
  lon_e7: isWhole(-1_800_000_000, 1_800_000_000),
  accuracy_m: isWhole(0),
});

const movementFields = {
  parcel_id: isText,
  leg_id: orNull(isText),
  from_holder: isHolder,
  to_holder: isHolder,
  handover_id: isText,
  grant_id: orNull(isText),
  position: orNull(isPosition),
  distance_to_place_m: orNull(isWhole(0)),
  evidence_refs: isListOf(isEvidence),
};

const isMovement = hasExactly(movementFields);

const CHECKS: Readonly<Record<FieldEventKind, Check>> = {
  COLLECT: isMovement,
  TRANSFER: isMovement,
  HANDOVER: isMovement,
  RETURN: isMovement,
  RETURN_HANDOVER: isMovement,
  PUT_BACK: hasExactly({ ...movementFields, item_inside: isOneOf(true) }),
  TAKE_CUSTODY: hasExactly({ ...movementFields, approval_id: isText, reason: isText }),
  MANUAL: hasExactly({
    ...movementFields,
    stated_at_ms: isWhole(0),
    keyed_by: isText,
    paper_code: orNull(isText),
  }),
  ATTEMPT_FAILED: hasExactly({
    parcel_id: isText,
    leg_id: orNull(isText),
    reason: isOneOf("NOT_FOUND", "NOT_ANSWERING", "REFUSED", "UNSAFE", "CLOSED"),
  }),
  PAYMENT_CLAIMED: hasExactly({ parcel_id: isText }),
  CODE_REJECTED: hasExactly({
    reason: isOneOf("WRONG_CODE", "ALREADY_USED", "LOCKED", "NOT_YET_VALID", "EXPIRED"),
    grant_id: orNull(isText),
  }),
  HEARTBEAT: hasExactly({
    battery_pct: isWhole(0, 100),
    mains: isFlag,
    unsynced: isWhole(0),
    booted: isFlag,
    open_compartment_ids: isListOf(isText),
  }),
};

export function isPayloadOf(kind: string, payload: unknown): boolean {
  return Object.hasOwn(CHECKS, kind) && CHECKS[kind as FieldEventKind](payload);
}
