import type { ProblemCode } from "../../lib/api/problem";
import type { Intent, NewKey } from "../../lib/api/intent";
import { type BookingForm, emptyForm, type Step } from "./model";
import type { BookingRequest } from "./port";

/** Exactly what was confirmed. It is never edited, only sent again or given up. */
export interface Attempt {
  request: BookingRequest;
  confirmedAt: number;
}

export interface DraftRefusal {
  code: ProblemCode;
  reference: string | null;
  /** The numbers and names the explanation needs. Drafts of older pages have none. */
  details?: Readonly<Record<string, unknown>>;
}

export interface Draft {
  id: string;
  /** Sent with the booking, however often it is sent. */
  key: string;
  /** Kept until the server answers, so the same address is never entered twice. */
  addressIntent: Intent | null;
  address: { id: string; request: string } | null;
  form: BookingForm;
  savedAt: number;
  /** Set from the moment the person confirms until the server answers. */
  attempt: Attempt | null;
  refusal: DraftRefusal | null;
}

export type DraftState = "needsPrice" | "noReply" | "refused";

export function draftState({ attempt, refusal }: Draft): DraftState {
  if (attempt) return "noReply";
  return refusal ? "refused" : "needsPrice";
}

/** The server forgets a key after a day. Beyond that, sending again could book a second parcel. */
const KEY_LIFE_MS = 23 * 60 * 60_000;

export function isKeySpent({ attempt }: Draft, now: number): boolean {
  return attempt !== null && now - attempt.confirmedAt > KEY_LIFE_MS;
}

export function newDraft(newKey: NewKey, now: number, form: BookingForm = emptyForm): Draft {
  return {
    id: newKey(),
    key: newKey(),
    addressIntent: null,
    address: null,
    form,
    savedAt: now,
    attempt: null,
    refusal: null,
  };
}

/** The server has already seen this key with another copy of the booking, such as one in another tab. */
export const SENT_BEFORE = "idempotency_key_reused" satisfies ProblemCode;

/**
 * The refused key belongs to the refused request, so the corrected one gets its own. A booking that
 * was sent before keeps its key, because with a new one it could be booked twice.
 */
export function afterRefusal(draft: Draft, refusal: DraftRefusal, newKey: NewKey): Draft {
  const key = refusal.code === SENT_BEFORE ? draft.key : newKey();
  return { ...draft, attempt: null, refusal, key };
}

export interface DraftOwner {
  personId: string;
  organisationId: string;
}

/** The booking being typed. Nobody asked for it to be kept or sent, so it is not one of the drafts. */
export interface Unfinished {
  draft: Draft;
  step: Step;
  changedAt: number;
}

/**
 * Bookings kept on this device only, each for a limited time and only for whoever typed it. Saving returns false when the browser refuses to keep it: the
 * booking then lives only as long as this page.
 */
export interface DraftStore {
  list: (owner: DraftOwner) => readonly Draft[];
  countElsewhere: (owner: DraftOwner) => number;
  /** False when the browser does not let this page look at what it keeps. */
  isReadable: () => boolean;
  save: (owner: DraftOwner, draft: Draft) => boolean;
  remove: (owner: DraftOwner, draftId: string) => void;
  removeAllOf: (personId: string) => void;
  /** Deletes what is past its time, whoever it belongs to. */
  tidy: () => void;
  /**
   * Someone signed in. What anyone else left unfinished is deleted. Their drafts are unsent work,
   * so those stay, unseen, until their own time is up.
   */
  arrive: (personId: string) => void;
  /** What one person would lose by clearing this device, in any organisation. */
  holdings: (personId: string) => { drafts: number; unanswered: number; unfinished: number };
  unfinished: (owner: DraftOwner) => Unfinished | null;
  /** There is one place for it, so the newest takes the place of any other. */
  keepUnfinished: (owner: DraftOwner, unfinished: Unfinished) => boolean;
  /** Does nothing when the one that is kept is another booking. */
  dropUnfinished: (owner: DraftOwner, draftId: string) => void;
  subscribe: (onChange: () => void) => () => void;
}
