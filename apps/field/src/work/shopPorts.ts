import type { Answer } from "./answer";
import type { PayToSeller } from "./ports";

/** What only the server knows about a parcel that is at a shop or on its way there. */
export interface ParcelDetail {
  readonly parcelId: string;
  readonly trackingNumber: string;
  readonly person: string;
  /** The same for every parcel of one phone number. It says nothing about the number. */
  readonly personKey: string;
  readonly contents: string | null;
  readonly place: "EXPECTED" | "HERE";
  /** The other phone of the shop can have put it on a shelf. */
  readonly shelf: string | null;
  readonly lastDayMs: number | null;
  readonly payToSeller: PayToSeller | null;
  readonly isFeeDue: boolean;
  readonly isKeptAsEvidence: boolean;
  readonly isSealed: boolean;
  /** Where it goes, when that is not this shop. */
  readonly goesTo: string | null;
  /** Someone the buyer named, whose ID is looked at. */
  readonly named: string | null;
}

/** Parcels that leave with one rider, or with whoever comes from one carrier. */
export interface Leaving {
  readonly id: string;
  readonly rider: { readonly id: string; readonly name: string } | null;
  readonly carrier: string | null;
  readonly atMs: number | null;
  readonly parcelIds: readonly string[];
}

export type ShopProblem = "NOT_ORDERED" | "EMPTY" | "DAMAGED";
export type NotWanted = "ordered" | "never" | "mind" | "cost" | "damaged" | "none";

/** What a shop needs from the server and the server cannot do yet. */
export interface ShopPort {
  parcels(): Promise<Answer<readonly ParcelDetail[]>>;
  leaving(): Promise<Answer<readonly Leaving[]>>;
  /** So that the shop's other phone finds it too. */
  shelve(parcelId: string, shelf: string, key: string): Promise<Answer<true>>;
  notFound(parcelId: string, key: string): Promise<Answer<string>>;
  /** Opens a case. The answer is its number. */
  problem(parcelId: string, what: ShopProblem, words: string, key: string): Promise<Answer<string>>;
  notWanted(parcelId: string, why: NotWanted, words: string, key: string): Promise<Answer<true>>;
}
