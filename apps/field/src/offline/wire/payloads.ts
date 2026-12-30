import type { VerifyOutcome } from "@easylocker/rules";

import type { NewerForm } from "./batch";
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

/**
 * Who collected it, as the staff said when they were asked. The name is never in a record: only
 * since when the buyer had named somebody, so that a name from before is seen to be one. Of an ID
 * the record says whether they saw one, and nothing else.
 */
export type TakenBy = { readonly id_seen: boolean | null } & (
  | { readonly who: "NAMED"; readonly named_since_ms: number }
  | { readonly who: "RECIPIENT" | "OTHER"; readonly named_since_ms: null }
);
export const WHO_TOOK_IT: NewerForm = "HANDOVER.id_seen";

/** One whole stop. It needs nothing that was sent before or after it. */
export type ToldStop = Circumstances & {
  readonly id: string;
  readonly arrived_at_ms: number;
  /** By the phone's running time, so a changed clock changes nothing. */
  readonly waited_ms: number;
  /** Without a number nobody can ask for calls. */
  readonly has_number: boolean;
  readonly calls: readonly { readonly at_ms: number; readonly result: CallResult }[];
  readonly left_because: LeftBecause | null;
};

const CALL_RESULTS = ["CONNECTED", "NO_ANSWER", "OFF", "DIALLER"] as const;
/** What the phone can honestly say about a call. */
export type CallResult = (typeof CALL_RESULTS)[number];
const LEFT_BECAUSE = ["RAIN", "LATE", "OTHER"] as const;
export type LeftBecause = (typeof LEFT_BECAUSE)[number];
const REASONS = ["NOT_FOUND", "NOT_ANSWERING", "REFUSED", "UNSAFE", "CLOSED"] as const;
const REASONS_OF_A_STOP = [...REASONS, "PAYMENT_NOT_ANSWERED", "LEFT_EARLY"] as const;
export type StopReason = (typeof REASONS_OF_A_STOP)[number];

/** Written only for a server that says it can read `visit`. */
export const WHOLE_STOP: NewerForm = "ATTEMPT_FAILED.visit";

/** A refusal with the visit of the rider who heard it. */
export const REFUSED_AT_THE_DOOR: NewerForm = "RECIPIENT_REFUSED.visit";
const REFUSALS = ["NOT_ORDERED", "DAMAGED", "CHANGED_MIND"] as const;

/** A server that names it reads a hash in place of the exact position, which then lies beside. */
export const SIGNS_HASH: NewerForm = "position_hash";

export const SAYS_WHO_SERVES: NewerForm = "ON_DUTY";

/** What the app says. The log takes the position apart from it before it signs. */
export interface Payloads {
  COLLECT: Movement;
  TRANSFER: Movement;
  /** `taken_by` only for a server that reads `WHO_TOOK_IT`. */
  HANDOVER: Movement & { readonly taken_by?: TakenBy };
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
    readonly reason: StopReason;
    readonly visit?: ToldStop;
  };
  /** The recipient saw the parcel, before they gave their code, and does not want it. */
  RECIPIENT_REFUSED: {
    readonly parcel_id: string;
    readonly reason: (typeof REFUSALS)[number] | "NOT_SAID";
    /** Null from a place. Only for a server that reads `REFUSED_AT_THE_DOOR`. */
    readonly visit?: (ToldStop & { readonly met: boolean }) | null;
  };
  /** What the recipient said, as evidence. Only the seller can confirm a payment. */
  PAYMENT_CLAIMED: { readonly parcel_id: string };
  CODE_REJECTED: {
    readonly reason: Exclude<VerifyOutcome, "ACCEPTED">;
    readonly grant_id: string | null;
  };
  /** Who stands at the counter from here on. Null while nobody does. Only for a server that reads
   * `SAYS_WHO_SERVES`. */
  ON_DUTY: {
    readonly person_id: string | null;
    readonly checked_by: "PIN" | "SIGN_IN" | null;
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
const isNamed = hasExactly({
  who: isOneOf("NAMED"),
  named_since_ms: isWhole(0),
  id_seen: orNull(isFlag),
});
const isUnnamed = hasExactly({
  who: isOneOf("RECIPIENT", "OTHER"),
  named_since_ms: isOneOf(null),
  id_seen: orNull(isFlag),
});
const isTakenBySomebody = hasExactly({
  ...movementFields,
  taken_by: (value) => isNamed(value) || isUnnamed(value),
});

const isReasonAlone = hasExactly({
  parcel_id: isText,
  leg_id: orNull(isText),
  reason: isOneOf(...REASONS),
});
const stopFields = {
  id: isText,
  arrived_at_ms: isWhole(0),
  waited_ms: isWhole(0),
  has_number: isFlag,
  calls: isListOf(hasExactly({ at_ms: isWhole(0), result: isOneOf(...CALL_RESULTS) })),
  left_because: orNull(isOneOf(...LEFT_BECAUSE)),
  position: movementFields.position,
  distance_to_place_m: movementFields.distance_to_place_m,
  evidence_refs: movementFields.evidence_refs,
};
const isWholeStop = hasExactly({
  parcel_id: isText,
  leg_id: orNull(isText),
  reason: isOneOf(...REASONS_OF_A_STOP),
  visit: hasExactly(stopFields),
});
const isRefusalAlone = hasExactly({ parcel_id: isText, reason: isOneOf(...REFUSALS) });
const isWholeRefusal = hasExactly({
  parcel_id: isText,
  reason: isOneOf(...REFUSALS, "NOT_SAID"),
  visit: orNull(hasExactly({ ...stopFields, left_because: isOneOf(null), met: isFlag })),
});
const saysWhyLeft: Check = (payload) => {
  const { reason, visit } = payload as { reason: StopReason; visit: ToldStop };
  return (reason === "LEFT_EARLY") === (visit.left_because !== null);
};

const isOnDuty = hasExactly({
  person_id: orNull(isText),
  checked_by: orNull(isOneOf("PIN", "SIGN_IN")),
});
const nobodyIsChecked: Check = (payload) => {
  const { person_id, checked_by } = payload as Payloads["ON_DUTY"];
  return person_id !== null || checked_by === null;
};

const CHECKS: Readonly<Record<FieldEventKind, Check>> = {
  COLLECT: isMovement,
  TRANSFER: isMovement,
  HANDOVER: (payload) => isMovement(payload) || isTakenBySomebody(payload),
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
  ATTEMPT_FAILED: (payload) =>
    isReasonAlone(payload) || (isWholeStop(payload) && saysWhyLeft(payload)),
  RECIPIENT_REFUSED: (payload) => isRefusalAlone(payload) || isWholeRefusal(payload),
  PAYMENT_CLAIMED: hasExactly({ parcel_id: isText }),
  CODE_REJECTED: hasExactly({
    reason: isOneOf("WRONG_CODE", "ALREADY_USED", "LOCKED", "NOT_YET_VALID", "EXPIRED"),
    grant_id: orNull(isText),
  }),
  ON_DUTY: (payload) => isOnDuty(payload) && nobodyIsChecked(payload),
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
