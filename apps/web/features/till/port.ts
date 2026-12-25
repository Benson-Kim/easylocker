import type { Problem } from "../../lib/api/problem";

/** The seller's own till. Buyers pay it directly, and nobody has checked whose it is. */
export interface Till {
  asOf: number;
  /** 0 while there is none. Sent back with a change, so that only one of two people is heard. */
  version: number;
  number: string | null;
  changedAt: number | null;
}

/** For whoever may change the till. Every call rejects with ApiFailure. */
export interface TillPort {
  read: (signal: AbortSignal) => Promise<Till>;
  set: (change: { version: number; number: string }, key: string) => Promise<Till>;
  /** What the till is now, from the refusal of a change to an older copy of it. */
  inClash: (problem: Problem) => Till | null;
}
