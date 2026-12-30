import type { Money } from "../../lib/format/values";

export const SELLER_STATUSES = ["pending", "active", "suspended", "closed"] as const;
export type SellerStatus = (typeof SELLER_STATUSES)[number];

export interface Seller {
  id: string;
  version: number;
  name: string;
  shortName: string;
  isBusiness: boolean;
  status: SellerStatus;
  registeredAt: number;
}

export interface Paper {
  id: string;
  version: number;
  kind: string;
  isPicture: boolean;
  sizeKb: number;
  answer: "pending" | "accepted" | "rejected";
  answeredBy: string | null;
  endsOn: string | null;
  sentAt: number;
}

export type Decision = "approve" | "reject" | "suspend" | "reinstate";

export interface PastDecision {
  decision: "approved" | "rejected" | "suspended" | "reinstated";
  reason: string;
  by: string;
  at: number;
}

export interface SellerLimits {
  parcelsPerDay: number;
  mostValue: Money;
}

export interface SellerDetails extends Seller {
  asOf: number;
  country: string;
  phone: string;
  email: string | null;
  address: string | null;
  /** Only its last characters, as the server gives it. */
  taxNumber: string | null;
  isTaxNumberChecked: boolean;
  /** Newest first, at most 50. */
  papers: readonly Paper[];
  decisions: readonly PastDecision[];
  /** Null when this person may not see them, or they could not be read. */
  limits: SellerLimits | null;
}

export interface SellerPageOf {
  asOf: number;
  sellers: readonly Seller[];
  nextCursor: string | null;
}

/** Every call rejects with ApiFailure. */
export interface SellersPort {
  /** Oldest first. */
  list: (status: SellerStatus, cursor: string | null, signal: AbortSignal) => Promise<SellerPageOf>;
  load: (sellerId: string, signal: AbortSignal) => Promise<SellerDetails>;
  decide: (
    request: { sellerId: string; version: number; decision: Decision; reason: string },
    key: string,
  ) => Promise<unknown>;
  answerPaper: (
    request: { sellerId: string; paperId: string; version: number; isGood: boolean },
    key: string,
  ) => Promise<unknown>;
}
