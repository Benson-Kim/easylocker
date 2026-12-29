import type { CounterParcelItem, GoesToView, ReportRequest } from "@easylocker/contracts";

import type { Answer } from "./answer";
import type { PayToSeller } from "./ports";

export interface GoesTo {
  readonly kind: GoesToView["kind"];
  /** Of a door only its area. */
  readonly name: string | null;
}

export interface Collector {
  /** As on their ID. */
  readonly name: string;
  readonly sinceMs: number;
}

/** What only the server knows about a parcel that is at a shop or on its way there. */
export interface ParcelDetail {
  readonly parcelId: string;
  readonly trackingNumber: string;
  readonly person: string;
  /** The same for every parcel of one phone number. It says nothing about the number. */
  readonly personKey: string;
  readonly contents: string | null;
  readonly place: CounterParcelItem["place"];
  /** The other phone of the shop can have put it on a shelf. */
  readonly shelf: string | null;
  readonly lastDayMs: number | null;
  /** What the buyer still has to pay the seller before the code. Whom to pay is asked when it is
   * shown, and never kept. */
  readonly owes: string | null;
  /** The buyer said that they paid, and the seller has not answered. Nothing goes out for that. */
  readonly saidPaidAtMs: number | null;
  readonly isFeeDue: boolean;
  readonly isKeptAsEvidence: boolean;
  readonly isSealed: boolean;
  /** Where it goes, when that is not this shop. */
  readonly goesTo: GoesTo | null;
  /** Whom the buyer lets collect. Undefined while the server does not say whether there is one. */
  readonly named?: Collector | null;
}

/** Parcels that leave with one rider, or with whoever comes from one carrier. */
export interface Leaving {
  readonly id: string;
  readonly rider: { readonly id: string; readonly name: string } | null;
  readonly carrier: string | null;
  readonly atMs: number | null;
  readonly parcelIds: readonly string[];
}

export type ShopProblem = Exclude<ReportRequest["what"], "NOT_FOUND">;
export type NotWanted = "ordered" | "never" | "mind" | "cost" | "damaged" | "none";

export interface WhomToPay {
  /** Null once somebody said that it was paid, so that nobody pays twice. */
  readonly pay: PayToSeller | null;
  readonly saidPaidAtMs: number | null;
}

/** What a shop needs from the server. An older one cannot do it, and then the app says so. */
export interface ShopPort {
  parcels(): Promise<Answer<readonly ParcelDetail[]>>;
  leaving(): Promise<Answer<readonly Leaving[]>>;
  /** So that the shop's other phone finds it too. */
  shelve(parcelId: string, shelf: string | null, key: string): Promise<Answer<true>>;
  notFound(parcelId: string, key: string): Promise<Answer<string>>;
  found(parcelId: string, key: string): Promise<Answer<true>>;
  payTo(parcelId: string): Promise<Answer<WhomToPay>>;
  /** Opens a case. The answer is its number. */
  problem(parcelId: string, what: ShopProblem, words: string, key: string): Promise<Answer<string>>;
  notWanted(parcelId: string, why: NotWanted, words: string, key: string): Promise<Answer<true>>;
}
