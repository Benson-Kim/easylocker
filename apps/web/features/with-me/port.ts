import type { Answer } from "@easylocker/contracts";

export interface PutDown {
  /** The correction, which is what somebody objects to. */
  id: string;
  parcelEndsIn: string;
  /** As whom the person has it by our word. */
  as: "RIDER" | "LOCATION" | "SELLER";
  happenedAt: number;
  writtenAt: number;
  /** What became of "I never had it". Null while the person has not said so. */
  objection: "waiting" | "looked" | null;
  /** What came out, in one of a few sentences. */
  answer: Exclude<Answer, "taker_described" | "your_shop_asked" | "nobody_asked"> | null;
}

export interface PutDownPage {
  asOf: number;
  /** A page has no version of its own. What a decision is about is told by the parcel. */
  version: number;
  parcels: readonly PutDown[];
  nextCursor: string | null;
}

/** Every call rejects with ApiFailure. */
export interface WithMePort {
  list: (cursor: string | null, signal: AbortSignal) => Promise<PutDownPage>;
  object: (correction: { id: string }, key: string) => Promise<unknown>;
}
