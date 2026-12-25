import type { CodStatus, WaiveReason } from "@easylocker/contracts";

import type { Problem } from "../../lib/api/problem";
import type { Money } from "../../lib/format/values";

export type PaymentStatus = CodStatus;

export const WAIVE_REASONS = [
  "PAID_ANOTHER_WAY",
  "AGREED_WITH_RECIPIENT",
  "WRONG_AMOUNT",
  "OTHER",
] as const satisfies readonly WaiveReason[];
export type { WaiveReason };

/** Where the buyer pays. Only whoever may change the till sees all of it. */
export type PayeeTill = { number: string } | { endsIn: string };

/** What the seller said about the money. */
export interface GivenAnswer {
  at: number;
  /** Null when no person of the seller gave it. */
  by: "you" | "colleague" | null;
  reason: WaiveReason | null;
  note: string | null;
}

export interface DuePayment {
  parcelId: string;
  /** Sent back with the answer, so that only one of two people is heard. */
  version: number;
  status: PaymentStatus;
  trackingNumber: string;
  recipientName: string;
  amount: Money;
  /** Null on a parcel that was booked before tills were kept. */
  till: PayeeTill | null;
  bookedAt: number;
  /** When the buyer said they paid. It proves nothing. */
  claimedAt: number | null;
  /** Since when the time to collect stands still. Null while it runs. */
  pausedSince: number | null;
  answer: GivenAnswer | null;
}

export interface PaymentPage {
  asOf: number;
  /** Waiting for an answer first, then expected, then answered. */
  payments: readonly DuePayment[];
  nextCursor: string | null;
  /** Whether a till is on file. Asked only when there is no payment, and null when nobody knows. */
  hasTill: boolean | null;
}

export type Answer =
  { kind: "confirm" } | { kind: "dispute" } | { kind: "waive"; reason: WaiveReason; note: string };
export type AnswerKind = Answer["kind"];

export interface AnswerRequest {
  parcelId: string;
  version: number;
  answer: Answer;
}

export interface Answered {
  version: number;
  status: PaymentStatus;
  at: number;
}

/** Every call rejects with ApiFailure. */
export interface PayOnDeliveryPort {
  load: (cursor: string | null, signal: AbortSignal) => Promise<PaymentPage>;
  answer: (request: AnswerRequest, key: string) => Promise<Answered>;
  /** What the payment is now, from the refusal of an answer to an older copy of it. */
  inClash: (problem: Problem) => DuePayment | null;
}
