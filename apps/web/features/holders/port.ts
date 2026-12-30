import type { ReadContact } from "../../components/staff/AskedPhone";
import type { ParcelStory } from "../staff-parcel/port";

/** Who can be written down as having a parcel. The buyer goes by the parcel's own id. */
export const HOLDER_KINDS = ["LOCATION", "RIDER", "SELLER", "RECIPIENT"] as const;
export type HolderKind = (typeof HOLDER_KINDS)[number];

export const WAYS_TO_KNOW = ["CALLED", "COUNTED", "PHOTO", "PAPER"] as const;
export type WayToKnow = (typeof WAYS_TO_KNOW)[number];

export interface Holder {
  kind: string;
  id: string;
}

/** Somebody or some place to choose from. */
export interface Choice {
  id: string;
  /** Null when the server does not say it. */
  name: string | null;
  /** The area of a place, or whom a rider rides for. */
  detail: string | null;
  /** The last digits, for two of one name. */
  phoneEnd: string | null;
  /** False when we know of no phone of this rider that works, so that it can fetch no code. */
  canFetchCodes?: boolean;
}

/** A correction that two people have not finished yet. */
export interface WaitingCorrection {
  approvalId: string;
  isAgreed: boolean;
}

export interface HolderFacts {
  asOf: number;
  version: number;
  story: ParcelStory;
  places: readonly Choice[];
  /** False when this person may only choose among the places that this parcel names. */
  hasEveryPlace: boolean;
  /** Known only when a record about this parcel names the seller. */
  sellerId: string | null;
  /** Null when they could not be read. */
  riders: readonly Choice[] | null;
  /** Null when nobody can tell. */
  waiting: readonly WaitingCorrection[] | null;
}

export interface WrittenCorrection {
  parcelId: string;
  to: Holder;
  happenedAt: number;
  evidence: string;
  hasAskedBuyer: boolean;
  /** The newest hand-over on record is itself wrong, so this may be from before it. */
  correctsLastHandoff: boolean;
}

export interface RiderGiven {
  parcelId: string;
  version: number;
  riderId: string;
}

/** Every call rejects with ApiFailure. */
export interface HoldersPort {
  forCorrection: (parcelId: string, signal: AbortSignal) => Promise<HolderFacts>;
  forRider: (parcelId: string, signal: AbortSignal) => Promise<HolderFacts>;
  contact: ReadContact;
  /** Writes it down and asks a colleague to agree. Repeating with the same key does neither twice. */
  write: (correction: WrittenCorrection, key: string) => Promise<{ approvalId: string }>;
  giveToRider: (given: RiderGiven, key: string) => Promise<unknown>;
}
