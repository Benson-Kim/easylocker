export type ReturnStatus = "EXPIRED" | "RETURNING" | "IN_CUSTODY" | "RETURNED";
export type ReturnReason = "NOT_COLLECTED" | "REFUSED" | "SELLER_ASKED";
export type ReturnView = "coming" | "returned" | "all";

export interface ReturnedParcel {
  id: string;
  trackingNumber: string;
  recipientName: string;
  status: ReturnStatus;
  /** Null while the server does not say why. */
  reason: ReturnReason | null;
  /** Who or what has it now. Null while the server does not say. */
  place: string | null;
}

export interface ReturnPage {
  asOf: number;
  parcels: readonly ReturnedParcel[];
  nextCursor: string | null;
}

export interface ReturnsPort {
  /** Rejects with ApiFailure. */
  load: (view: ReturnView, cursor: string | null, signal: AbortSignal) => Promise<ReturnPage>;
}
