import type { Money } from "../../lib/format/values";
import type { PageOf } from "../../lib/usePaged";
import type { MethodKind } from "../fee-payment/port";

export type EntryKind = "TOP_UP" | "FEE" | "REFUND";

/** Something that moved our fee balance, or that may still do so. */
export interface BalanceEntry {
  id: string;
  kind: EntryKind;
  at: number;
  amount: Money;
  direction: "in" | "out";
  method: MethodKind | null;
  /** The parcel that a fee or a refund is about. */
  parcel: { id: string; trackingNumber: string } | null;
  /** As the server names it. Only `PAID` counts in the balance. */
  status: string;
}

export interface TopUpRules {
  least: Money;
  most: Money;
  suggested: readonly Money[];
}

export interface BalancePage extends PageOf {
  /** Below zero when fees are owed. */
  balance: Money;
  /** Fees that wait to be paid. Null when there are none. */
  due: { parcels: number; amount: Money } | null;
  /** Set for a seller who pays before each booking and has too little for the next one. */
  blocked: { needed: Money; what: readonly ("BOOKINGS" | "RETURNS")[] } | null;
  topUp: TopUpRules;
  entries: readonly BalanceEntry[];
}

export interface TaxInvoice {
  number: string;
  /** Such as `ISSUED` or `VOID`. */
  status: string;
  /** The number of the one that took its place. */
  replacedBy: string | null;
}

export interface Statement {
  id: string;
  /** A whole month where the seller is, as `2026-12`. */
  month: string;
  isClosed: boolean;
  parcels: number;
  fees: Money;
  topUps: Money;
  refunds: Money;
  /** Null until the tax invoice of this month exists. */
  invoice: TaxInvoice | null;
}

export type RefundReason = "CANCELLED" | "PAID_TWICE" | "LOST" | "OTHER";

export interface Refund {
  id: string;
  at: number;
  reason: RefundReason;
  trackingNumber: string | null;
  amount: Money;
  /** The state of the payment back to the seller. */
  status: string;
  /** Null when it goes into the fee balance. */
  phone: string | null;
}

export interface StatementPage extends PageOf {
  statements: readonly Statement[];
  /** The newest ones. They come with the first page only. */
  refunds: readonly Refund[];
}

/** `invoice` is the one that counts now: the replacement where the first was cancelled. */
export type StatementFile = "statement" | "invoice";

/** Every call rejects with ApiFailure. */
export interface MoneyPort {
  balance: (cursor: string | null, signal: AbortSignal) => Promise<BalancePage>;
  statements: (cursor: string | null, signal: AbortSignal) => Promise<StatementPage>;
  file: (statementId: string, which: StatementFile) => Promise<File>;
}
