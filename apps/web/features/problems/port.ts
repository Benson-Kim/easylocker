import type { Wait } from "../../lib/api/failure";
import type {
  Answer,
  AppliedState,
  ExceptionStatus,
  ReportedEventView,
} from "@easylocker/contracts";

import type { Choice, Holder } from "../holders/port";
import type { AskedBack, Handoff } from "../parcel-detail/port";

export type ProblemStatus = ExceptionStatus;

export const PROBLEM_KINDS = [
  "not_holder",
  "grant_reused",
  "bad_grant",
  "revoked_device",
  "device_not_active",
  "wrong_device",
  "after_terminal",
  "wrong_state",
  "bad_time",
  "quarantined",
  "unconfirmed",
  "contents_unknown",
  "sequence_gap",
  "missing_events",
  "put_back",
  "collected_after_cancel",
  "code_locked",
  "standing_still",
  "phone_on_hold",
  "left_with_parcels",
  "rider_silent",
  "released_in_fault",
  "message_not_delivered",
  "number_change_asked",
  "number_change_objected",
  "given_to_earlier_number",
] as const;
/** Also `unknown`, for a kind that a newer server has and this page has never heard of. */
export type ProblemKind = (typeof PROBLEM_KINDS)[number] | "unknown";

export const RULINGS = [
  "accepted",
  "rejected",
  "noted",
  "resumed",
  "sent_back",
  "settled",
] as const;
export type Ruling = (typeof RULINGS)[number];
/** What somebody is told after they said that we wrote something wrong down. */
export const ANSWERS = [
  "record_found",
  "seen_there",
  "taker_described",
  "found_elsewhere",
  "our_mistake",
  "not_found",
  "your_shop_asked",
  "nobody_asked",
] as const satisfies readonly Answer[];
export type { Answer };
export type Objection = "holder" | "seller" | "recipient";
export const PROBLEM_STATUSES = [
  "open",
  "in_review",
  "escalated",
  "resolved",
] as const satisfies readonly ProblemStatus[];

export interface Problem {
  id: string;
  version: number;
  kind: ProblemKind;
  status: ProblemStatus;
  parcelId: string | null;
  deviceId: string | null;
  missing: { first: number; last: number } | null;
  /** Whom it is about, such as a rider who does not answer. */
  personId: string | null;
  /** Somebody says that what our own staff wrote down is wrong: whoever is written down as having
   * the parcel, a recipient who never got it, or a seller who never asked for it back. */
  objection: Objection | null;
  /** What whoever objected was told. */
  answer: Answer | null;
  /** The record names another giver or taker than a correction that two of us made. */
  unlikeCorrection: "from" | "to" | null;
  reviewerId: string | null;
  reviewerName: string | null;
  raisedAt: number;
  /** By when somebody has to decide. */
  dueAt: number | null;
  settled: {
    ruling: Ruling | null;
    reason: string | null;
    by: string | null;
    byName: string | null;
    at: number | null;
  } | null;
}

/** One side of a hand-off as a device names it: a kind and an id, never a name. */
export interface NamedHolder {
  kind: string;
  id: string;
}

export interface DeviceRecord {
  id: string;
  deviceId: string;
  number: number | null;
  kind: string | null;
  state: AppliedState;
  flags: readonly ReportedEventView["flags"][number][];
  /** The device's own clock, which may be wrong. */
  deviceTime: number | null;
  receivedAt: number;
  movement: {
    from: NamedHolder;
    to: NamedHolder;
    hasCode: boolean;
    distanceM: number | null;
    photos: number;
    paperTime: number | null;
  } | null;
  /** Everything the device said, as text. The server takes codes out. */
  said: string | null;
}

/** The newest correction of a parcel, for whoever has to look at it again. */
export interface WhatWeWrote {
  from: Holder;
  to: Holder;
  names: Readonly<Record<string, Choice>>;
  happenedAt: number;
  evidence: string;
  /** Everybody who wrote it, agreed to it or put it on the record. */
  people: readonly { id: string; name: string | null }[];
  approvalId: string | null;
}

/** A delivery that no code and no device stands for. Its recipient can deny it for a while. */
export interface OurWord {
  /** Who had it before. It can only go back there. */
  giver: Holder;
  people: readonly { id: string; name: string | null }[];
  writtenAt: number;
  objectUntil: number;
  said: "on_the_page" | "by_calling" | "by_ussd" | null;
  saidAt: number | null;
  /** Two people wrote that the parcel is where it was before. */
  isUndone: boolean;
  answer: Answer | null;
  /** Until then no claim ends and no money counts as settled. */
  mayStillChange: boolean;
}

/** What one person left for the next, when a problem went from one to the other. */
export interface Note {
  kind: "handed_over" | "put_down" | "said";
  text: string;
  byName: string | null;
  toName: string | null;
  at: number;
}

export interface Colleague {
  id: string;
  name: string;
  tasks: number;
}

export interface ProblemDetails extends Problem {
  asOf: number;
  records: readonly DeviceRecord[];
  /** Null when there is none, or this person may not see it. */
  /** Set when the parcel was kept back, because the one who looks opened too many for now. */
  wait?: Wait | null;
  parcel: {
    id: string;
    trackingNumber: string;
    status: string;
    lastHandoff: Handoff | null;
    askedBack: AskedBack | null;
  } | null;
  device: {
    id: string;
    status: string;
    userId: string | null;
    lastHeardAt: number | null;
    /** Every number up to it is here. */
    completeThrough: number;
    lastNumber: number;
  } | null;
  /** What an objection is against. Null when it could not be read. */
  wrote: WhatWeWrote | null;
  /** Set for a recipient who says that they never got it. */
  ourWord: OurWord | null;
  notes: readonly Note[];
  /** The latest request to a second person about this record, while it can still be used. */
  second: { id: string; isApproved: boolean } | null;
  /** The names of places, by id. Empty for whoever may not read places. */
  placeNames: Readonly<Record<string, string>>;
}

export const WHOSE = ["anyone", "me", "nobody"] as const;
export type Whose = (typeof WHOSE)[number];

export interface ProblemFilter {
  status: ProblemStatus;
  kind: ProblemKind | null;
  whose: Whose;
}

/** Every problem that is not settled, however many there are. */
export type ProblemCounts = Readonly<Record<Exclude<ProblemStatus, "resolved">, number>> & {
  overdue: number;
  mine: number;
};

export interface UrgentProblems {
  problems: readonly Problem[];
  hasMore: boolean;
}

export interface ProblemPage {
  asOf: number;
  problems: readonly Problem[];
  /** What cannot wait for its turn, with the first page of what waits. Null when it was not read. */
  urgent?: UrgentProblems | null;
  /** With the first page of any view. Null when nobody could count. */
  counts?: ProblemCounts | null;
  nextCursor: string | null;
}

export interface Step {
  id: string;
  version: number;
}

export const TO_CALL = ["RIDER", "NAMED_PERSON", "CARRIER", "EMERGENCY"] as const;
export interface Call {
  who: (typeof TO_CALL)[number];
  name: string | null;
  phone: string | null;
}

export interface HeldParcels {
  parcels: readonly { id: string; trackingNumber: string; status: string }[];
  hasMore: boolean;
}

/** Every call rejects with ApiFailure. */
export interface ProblemsPort {
  list: (filter: ProblemFilter, cursor: string | null, signal: AbortSignal) => Promise<ProblemPage>;
  load: (id: string, signal: AbortSignal) => Promise<ProblemDetails>;
  /** Written down with who asked. In the order to call them. */
  whomToCall: (id: string, signal: AbortSignal) => Promise<readonly Call[]>;
  /** Each parcel counts for whoever asks. */
  parcelsOf: (personId: string, signal: AbortSignal) => Promise<HeldParcels>;
  take: (step: Step, key: string) => Promise<unknown>;
  passUp: (step: Step, key: string) => Promise<unknown>;
  settle: (
    step: Step & {
      ruling: Ruling;
      reason: string;
      approvalId: string | null;
      answer?: Answer | null;
    },
    key: string,
  ) => Promise<unknown>;
  colleagues: (signal: AbortSignal) => Promise<readonly Colleague[]>;
  handOver: (step: Step & { to: string; note: string }, key: string) => Promise<unknown>;
  putDown: (step: Step & { note: string }, key: string) => Promise<unknown>;
  /** The first of two people asks for a hand-over without a checked code to count. */
  askSecond: (request: { problemId: string; reason: string }, key: string) => Promise<unknown>;
  closeGap: (
    gap: { deviceId: string; first: number; last: number; reason: string },
    key: string,
  ) => Promise<unknown>;
}
