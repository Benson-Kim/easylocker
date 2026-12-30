import type { Money } from "../../lib/format/values";

export interface Destination {
  kind: "locker" | "door" | "point";
  /** Null when the server has no name for it. */
  place: string | null;
}

export interface ParcelSummary {
  id: string;
  trackingNumber: string;
  recipientName: string;
  destination: Destination;
  status: string;
  /** One side of the hand-off has reported and the other has not. */
  deliveryUnconfirmed: boolean;
  /** What the recipient pays the seller. Null when nothing is due. */
  payOnDelivery: Money | null;
  /** What became of that payment. Null when nothing is due, or nobody has written it down. */
  payOnDeliveryStatus: string | null;
  bookedAt: number;
}

export interface UnsentBooking {
  key: string;
  /** Where the person can finish or check it. */
  href: string;
  recipientName: string;
  destination: Destination;
  payOnDelivery: Money | null;
  savedAt: number;
  state: "NOT_SENT" | "SENDING" | "NO_REPLY" | "REFUSED";
}

export interface ParcelPage {
  /** Server time the list was read, in epoch milliseconds. */
  asOf: number;
  parcels: readonly ParcelSummary[];
  nextCursor: string | null;
}

export type DestinationFilter = "DOOR" | "POINT" | "LOCKER";

export interface ParcelFilters {
  search: string;
  statuses: readonly string[];
  destinations: readonly DestinationFilter[];
  /** Whole days in the organisation's zone, as YYYY-MM-DD. Both are included. */
  bookedFrom: string | null;
  bookedTo: string | null;
  needsAttention: boolean;
}

export interface ParcelListPort {
  /** Rejects with ApiFailure. */
  load: (filters: ParcelFilters, cursor: string | null, signal: AbortSignal) => Promise<ParcelPage>;
}
