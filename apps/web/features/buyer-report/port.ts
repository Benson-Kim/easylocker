import type { Answers } from "@easylocker/contracts";

type Case = NonNullable<Answers["GET /parcels/{parcelId}/case"]["case"]>;
export type Problem = Exclude<Case["kind"], "payment_query"> | NonNullable<Case["trouble"]>;
export type EntryKind = Case["entries"][number]["kind"];

export interface ReportPhoto {
  id: string;
  /** Deleted, as every photo is after a time. */
  isGone: boolean;
}

export interface BuyersEntry {
  kind: EntryKind;
  at: number;
  words: string;
  photos: readonly ReportPhoto[];
}

export interface BuyersReport {
  number: string;
  /** Null for a word that this page does not know. */
  problem: Problem | null;
  at: number;
  isClosed: boolean;
  /** When false the entries are empty, because the buyer did not agree. */
  maySee: boolean;
  entries: readonly BuyersEntry[];
}

export interface BuyerReportPort {
  /** Null when the buyer reported nothing that is for the seller. */
  load: (parcelId: string, signal: AbortSignal) => Promise<BuyersReport | null>;
  /** The picture itself, for an image tag. */
  photo: (parcelId: string, photoId: string) => Promise<string>;
}
