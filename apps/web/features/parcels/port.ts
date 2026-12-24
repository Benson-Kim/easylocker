import type { Money } from "../../lib/format/values";

export interface Destination {
  kind: "locker" | "door" | "point";
  place: string;
}

export interface ParcelSummary {
  id: string;
  trackingNumber: string;
  recipientName: string;
  destination: Destination;
  status: string;
  /** One side of the hand-off has reported and the other has not. */
  deliveryUnconfirmed: boolean;
  fee: Money;
}

export interface UnsentBooking {
  /** The idempotency key the booking was saved with. */
  key: string;
  recipientName: string;
  destination: Destination;
  fee: Money;
  savedAt: number;
  state: "NOT_SENT" | "SENDING";
}

export interface ParcelPage {
  /** Server time the list was read, in epoch milliseconds. */
  asOf: number;
  parcels: readonly ParcelSummary[];
}

export interface ParcelListPort {
  /** Rejects with ApiFailure. */
  load: (signal: AbortSignal) => Promise<ParcelPage>;
}
