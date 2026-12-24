import type { Money } from "../../lib/format/values";

export interface PaymentSnapshot {
  status: string;
  asOf: number;
  amount: Money;
  recipientName: string;
  promptSentAt: number;
  reference: string;
}

export interface PaymentStatusPort {
  /** Asks the server for the newest result. Never starts a payment. Rejects with ApiFailure. */
  check: (signal: AbortSignal) => Promise<PaymentSnapshot>;
}
