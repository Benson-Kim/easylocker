import type { HandoffView, ParcelView } from "@easylocker/contracts";
import type { ParcelSize } from "@easylocker/rules";

import type { WeekdayHours } from "../../lib/format/openingHours";
import type { Money } from "../../lib/format/values";

export type PartyKind = "SELLER" | "RIDER" | "LOCATION" | "COMPARTMENT" | "RECIPIENT" | "OPERATOR";

/** A person is named only when they work for the reader's own organisation. */
export interface Party {
  kind: PartyKind;
  organisation: string | null;
  person: string | null;
  place: string | null;
}

export interface Handoff {
  /** What happened, in the words of the custody rules. */
  movement: HandoffView["movement"];
  from: Party;
  to: Party;
  occurredAt: number;
  recordedAt: number;
  /** Only one side has reported it so far. */
  isUnconfirmed: boolean;
  isOnPaper: boolean;
  /** No device reported it: two people of support wrote it down later. */
  isCorrection: boolean;
  /** What two people of support wrote down. Null for what a device reported. */
  correctionId: string | null;
}

export const CANCEL_REASONS = [
  "CHANGED_MIND",
  "BOOKED_BY_MISTAKE",
  "NOT_PAID",
  "SOLD_ELSEWHERE",
  "OTHER",
] as const;
export type CancelReason = (typeof CANCEL_REASONS)[number];

/** Who asked for the way back, and why when it was our own staff. */
export interface AskedBack {
  by: "SELLER" | "OUR_STAFF";
  staffReason: "SELLER_ASKED" | "SELLER_NOT_REACHED" | "PLACE_CLOSES" | "NOT_DELIVERABLE" | null;
}

export interface ParcelDetails {
  id: string;
  /** Sent back with every change, so an old copy never overwrites a newer one. */
  version: number;
  asOf: number;
  trackingNumber: string;
  status: ParcelView["status"];
  service: "SAME_DAY" | "NEXT_DAY" | "STANDARD";
  bookedAt: number;
  recipient: { name: string; phone: string; email: string | null };
  destination: {
    kind: "DOOR" | "POINT" | "LOCKER";
    name: string | null;
    address: { text: string; landmark: string | null; area?: string | null } | null;
    place: { area: string; status: string; hours: readonly WeekdayHours[] } | null;
  };
  size: ParcelSize;
  contents: string;
  declaredValue: Money | null;
  payOnDelivery: Money | null;
  /** What became of that payment. Null when nothing is due, or nobody has written it down. */
  payOnDeliveryStatus: string | null;
  price: { total: Money; lines: readonly { kind: string; amount: Money }[] };
  /** Oldest first, as the server sends them. */
  handoffs: readonly Handoff[];
  hasEarlierHandoffs: boolean;
  pickupDeadline: number | null;
  /** Set while the time to collect stands still because the buyer waits for the seller's answer. */
  deadlinePausedSince: number | null;
  failedAttempts: number;
  cancellation: { reason: CancelReason; note: string | null } | null;
  canCancel: boolean;
  /** What the server says comes back on cancelling. Null while it says nothing about that. */
  refundOnCancel: Money | null;
  canRequestReturn: boolean;
  /** Null when nobody asked, as after a refusal, and when the server does not know. */
  askedBack: AskedBack | null;
  /** Whoever takes the parcel has to see what is inside before it is sealed. */
  needsContentsCheck: boolean;
  isDroppedOff: boolean;
  collectedFrom: string | null;
}

export interface CancelRequest {
  parcelId: string;
  version: number;
  reason: CancelReason;
  note: string;
  /** The seller promises to send the money back that the recipient paid them. */
  willPayBack: boolean;
}

/** Every call rejects with ApiFailure. */
export interface ParcelDetailPort {
  load: (parcelId: string, signal: AbortSignal) => Promise<ParcelDetails>;
  cancel: (request: CancelRequest, key: string) => Promise<unknown>;
  /** Takes a place at the point or locker again. Harmless while one is still kept. */
  keepPlace: (request: { parcelId: string }, key: string) => Promise<{ keptUntil: number }>;
  requestReturn: (
    request: { parcelId: string; version: number; willPayBack: boolean },
    key: string,
  ) => Promise<unknown>;
  /** The seller says that none of theirs asked for the parcel back. */
  denyAsking: (request: { parcelId: string }, key: string) => Promise<unknown>;
}
