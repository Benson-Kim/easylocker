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
  /**
   * Buyers who say they paid and wait for an answer. `isMore` when there are others besides.
   * Null when nobody can say, and undefined when this person may not answer them.
   */
  claims?: { count: number; amount: Money; isMore: boolean } | null;
  /**
   * Where buyers pay the seller. Null while there is none, and undefined when it was not asked.
   * The number is null for whoever may not change it.
   */
  till?: { number: string | null } | null;
  /** Why a document has to be sent again. */
  refusedDocument?: string | null;
}

export interface SellerHomePort {
  /** Rejects with ApiFailure. */
  load: (signal: AbortSignal) => Promise<HomeSummary>;
}
