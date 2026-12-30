import type {
  GrantItem,
  GrantPurpose,
  GrantStatus,
  ReplaceReason,
  ResendReason,
} from "@easylocker/contracts";

import type { ReadContact } from "../../components/staff/AskedPhone";

import type { ParcelDetails } from "../parcel-detail/port";
import type { OurWord, Problem } from "../problems/port";

export type { ReplaceReason, ResendReason };
export const RESEND_REASONS = [
  "not_received",
  "lost",
  "phone_changed",
] as const satisfies readonly ResendReason[];
export const REPLACE_REASONS = [
  "locked_out",
  "seen_by_others",
  "expired",
  "not_working",
] as const satisfies readonly ReplaceReason[];

/** What is known about one secret code. The code itself is known to nobody here. */
export interface CodeRecord {
  id: string;
  version: number;
  purpose: GrantPurpose;
  status: GrantStatus;
  heldBy: GrantItem["held_by"];
  /** Which code of this hand-off it is, from 1. */
  turn: number;
  wrongTries: number;
  wrongTriesAllowed: number;
  madeAt: number;
  worksUntil: number;
  /** A later code of the same hand-off took its place. */
  isReplaced: boolean;
}

export const SEND_BACK_REASONS = [
  "SELLER_ASKED",
  "SELLER_NOT_REACHED",
  "PLACE_CLOSES",
  "NOT_DELIVERABLE",
] as const;
export type SendBackReason = (typeof SEND_BACK_REASONS)[number];

export interface ParcelStory {
  asOf: number;
  version: number;
  parcel: ParcelDetails;
  /** The shop or locker it goes to. Null for a door. */
  destinationPlace: { id: string; name: string | null; area: string | null } | null;
  /** Newest first. Null when this person may not see them, or they could not be read. */
  codes: { items: readonly CodeRecord[]; hasMore: boolean } | null;
  problems: readonly Problem[] | null;
  /** Set when the recipient has it only because our staff wrote so. */
  ourWord: OurWord | null;
}

/** Every call rejects with ApiFailure. */
export interface StaffParcelPort {
  load: (parcelId: string, signal: AbortSignal) => Promise<ParcelStory>;
  contact: ReadContact;
  sendAgain: (request: { codeId: string; reason: ResendReason }, key: string) => Promise<unknown>;
  replace: (
    request: {
      codeId: string;
      version: number;
      reason: ReplaceReason;
      isPersonChecked: boolean;
      approvalId: string | null;
    },
    key: string,
  ) => Promise<unknown>;
  sendBack: (
    request: { parcelId: string; version: number; reason: SendBackReason },
    key: string,
  ) => Promise<unknown>;
  /** The recipient called: they never got what we wrote that they have. */
  neverGotIt: (request: { parcelId: string; note: string }, key: string) => Promise<unknown>;
  /** The first of two people asks. Answers with the id of the request. */
  askSecond: (
    request: { kind: "extra_code" | "take_custody"; subjectId: string; reason: string },
    key: string,
  ) => Promise<{ approvalId: string }>;
}
