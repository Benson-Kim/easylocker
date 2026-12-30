import type { Money } from "../../lib/format/values";

/**
 * The ways to pay our fee that this page can draw. The server says which of them are open to a
 * seller, and one that is not named here is never offered.
 */
export const METHODS = ["mpesa", "airtel", "bank"] as const;
export type MethodKind = (typeof METHODS)[number];
export type MobileKind = Exclude<MethodKind, "bank">;

export type Purpose = { kind: "due" } | { kind: "topUp"; amount: Money };

/** What somebody types on their own phone when they pay without a prompt. */
export interface PayTo {
  number: string;
  reference: string;
}

export interface BankAccount extends PayTo {
  name: string;
  bank: string;
}

interface AnyMethod {
  /** The most that can be paid this way at once. Null when the server names no limit. */
  most: Money | null;
}
export type Method = AnyMethod &
  (
    | { kind: MobileKind; takesPrompt: boolean; payTo: PayTo | null }
    | { kind: "bank"; account: BankAccount }
  );

export type PayLine =
  { kind: "fees"; parcels: number; amount: Money } | { kind: "topUp"; amount: Money };

export type FailureReason = "NO_FUNDS" | "WRONG_PIN" | "OVER_LIMIT" | "OTHER";

export interface FeePayment {
  id: string;
  method: MethodKind;
  /** A prompt we sent to a phone, or something the payer does by themselves. */
  way: "prompt" | "typed";
  /** As the server names it. Only `PAID` means that the money is ours. */
  status: string;
  /** The server's time for this answer, never this device's. */
  asOf: number;
  startedAt: number;
  endedAt: number | null;
  amount: Money;
  /** Set when some money came that is not the amount asked for. */
  received: Money | null;
  payerPhone: string | null;
  payTo: PayTo | null;
  account: BankAccount | null;
  reference: string;
  receipt: string | null;
  reason: FailureReason | null;
}

export interface Offer {
  asOf: number;
  lines: readonly PayLine[];
  total: Money;
  methods: readonly Method[];
  payerPhone: string | null;
  /** A payment that is not settled. The server takes no second one until it is. */
  unfinished: FeePayment | null;
}

export interface StartPayment {
  purpose: Purpose;
  /** What was on the screen. The server refuses it when it is no longer what is owed. */
  amount: Money;
  method: MethodKind;
  way: FeePayment["way"];
  phone: string | null;
}

/** Every call rejects with ApiFailure. No call can say that something was paid. */
export interface FeePaymentPort {
  offer: (purpose: Purpose, signal: AbortSignal) => Promise<Offer>;
  start: (payment: StartPayment, key: string) => Promise<FeePayment>;
  read: (paymentId: string, signal: AbortSignal) => Promise<FeePayment>;
}
