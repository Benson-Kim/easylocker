import type { ParcelSize } from "@easylocker/rules";

/** What goes on a label. It never holds a collection code, and nobody can ask for one here. */
export interface LabelParcel {
  asOf: number;
  trackingNumber: string;
  /** Never with the phone: see `labelWords`. */
  recipientName: string;
  destination: { kind: "DOOR" | "POINT" | "LOCKER"; words: string };
  size: ParcelSize;
  /** False once somebody has taken the parcel. */
  isWithSeller: boolean;
}

export interface LabelPort {
  /** Rejects with ApiFailure. */
  load: (parcelId: string, signal: AbortSignal) => Promise<LabelParcel>;
}
