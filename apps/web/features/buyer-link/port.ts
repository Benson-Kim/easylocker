/** Neither the parcel's number nor the buyer's phone: a picture of this page gives nobody both. */
export interface LinkedParcel {
  asOf: number;
  buyerName: string;
  contents: string;
  /** It ended, so there is nothing left to follow. */
  isOver: boolean;
}

export interface BuyerLink {
  /** Shown once. The server keeps only what it needs to know it again. */
  token: string;
  worksUntil: number;
}

export interface BuyerLinkPort {
  /** Rejects with ApiFailure. */
  load: (parcelId: string, signal: AbortSignal) => Promise<LinkedParcel>;
  make: (parcelId: string, key: string) => Promise<BuyerLink>;
}
