import type { Draft, Unfinished } from "./drafts";
import type { Step } from "./model";

export interface Opened {
  kind: "open";
  /** Null for an empty form. */
  draft: Draft | null;
  step: Step;
}

/** Something else is half typed, and only the person can say which one to go on with. */
export interface Question {
  kind: "ask";
  unfinished: Unfinished;
  /** The stored draft it changes, which stays when the changes are given up. */
  isStoredToo: boolean;
  otherwise: Opened;
}

export type Opening = Opened | Question;

export interface OpeningFacts {
  unfinished: Unfinished | null;
  drafts: readonly Draft[];
  /** The draft or the filled-in form that was asked for. */
  wanted: Draft | null;
  step: Step;
}

/** What the booking page starts with. An attempt that was already sent always wins over its form. */
export function openingOf({ unfinished, drafts, wanted, step }: OpeningFacts): Opening {
  const otherwise: Opened = { kind: "open", draft: wanted, step };
  if (!unfinished || wanted?.attempt) return otherwise;
  const stored = drafts.find(({ id }) => id === unfinished.draft.id) ?? null;
  const isSent =
    stored !== null && (stored.attempt !== null || stored.key !== unfinished.draft.key);
  const current: Unfinished = isSent ? { ...unfinished, draft: stored } : unfinished;
  if (wanted?.id === current.draft.id) {
    return { kind: "open", draft: current.draft, step: step === "review" ? step : current.step };
  }
  if (current.draft.attempt) {
    const isAsStored = wanted !== null && drafts.includes(wanted);
    return isAsStored ? otherwise : { kind: "open", draft: current.draft, step: "review" };
  }
  return { kind: "ask", unfinished: current, isStoredToo: stored !== null, otherwise };
}
