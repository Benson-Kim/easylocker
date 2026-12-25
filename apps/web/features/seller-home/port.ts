import type { Money } from "../../lib/format/values";

export interface HomeCounts {
  needsAttention: number;
  inTransit: number;
  waiting: number;
  deliveredThisWeek: number;
}

export interface HomeSummary {
  asOf: number;
  /** False until the seller's first booking. */
  hasParcels: boolean;
  /** Null while the server does not count. The groups are then links without a number. */
  counts: HomeCounts | null;
  /** Null when the server sends none, or this person may not see it. */
  feeBalance: Money | null;
  /** Recipients who say they paid. Null when the server sends none. */
  claims: { count: number; amount: Money } | null;
  /** Where recipients pay the seller. Undefined while the server knows no such thing. */
  till?: { number: string } | null;
  /** Why a document has to be sent again. */
  refusedDocument?: string | null;
}

export interface SellerHomePort {
  /** Rejects with ApiFailure. */
  load: (signal: AbortSignal) => Promise<HomeSummary>;
}
