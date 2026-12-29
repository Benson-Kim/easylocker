import type { ReadContact } from "../../components/staff/AskedPhone";
import type { Wait } from "../../lib/api/failure";
import type { Choice, Holder } from "../holders/port";
import type { ProblemDetails } from "../problems/port";
import type { SettingValue } from "../settings/port";
import type { ParcelStory } from "../staff-parcel/port";

export const REQUEST_STATUSES = [
  "open",
  "approved",
  "used",
  "declined",
  "lapsed",
  /** Roles that nobody else agreed to. There is nothing to answer. */
  "alone",
  "emergency",
] as const;
export type RequestStatus = (typeof REQUEST_STATUSES)[number];
/** What two people agree to. Places and settings are asked for elsewhere on the server. */
export type RequestAbout =
  | "extra_code"
  | "take_custody"
  | "accept_hand_over"
  | "correct_holder"
  | "open_place"
  | "change_setting"
  | "give_role"
  /** One that a newer server has and this page cannot judge. */
  | "unknownStep";
/** The kinds of requests that the server lists apart. */
export const REQUEST_GROUPS = ["parcels", "places", "people", "settings"] as const;
export type RequestGroup = (typeof REQUEST_GROUPS)[number];

export interface Request {
  id: string;
  version: number;
  about: RequestAbout;
  /** The id of what it is about, or the server's name of a setting. */
  subjectId: string;
  /** The name of a place or of a person. */
  subjectName: string | null;
  reason: string;
  status: RequestStatus;
  /** The role that is asked for. */
  role: string | null;
  /** Null when it was done on the server itself. */
  askedBy: string | null;
  /** Null when the server does not say it to this person. */
  askedByName: string | null;
  askedAt: number;
  /** After this nobody can answer or use it. Null when it has no end. */
  endsAt: number | null;
  answeredBy: string | null;
  answeredByName: string | null;
  answeredAt: number | null;
  usedAt: number | null;
  /** False once what it is about is no longer as it was when it was asked. */
  stillApplies: boolean;
  /** The records a place would open without. */
  missing: readonly string[];
}

export interface PlaceFacts {
  id: string;
  name: string;
  kind: string;
  status: string;
  address: string;
  area: string;
  landmark: string | null;
  hours: readonly { weekday: number; opens: string; closes: string }[] | null;
  terms: { maxParcels: number; maxDays: number } | null;
}

/** The value for everywhere, as it is and as it would be. */
export interface SettingFacts {
  name: string;
  description: string;
  kind: string;
  currency: string | null;
  before: SettingValue;
  after: SettingValue;
  /** Null for as soon as it is approved. */
  from: number | null;
}

export interface RoleFacts {
  name: string;
  phone: string | null;
  /** What the person has with us now. */
  before: readonly string[];
  /** What they would have. Null when nobody can say which role the new one replaces. */
  after: readonly string[] | null;
  isNew: boolean;
}

/** Who has a parcel by the record, and who has it by what a colleague wrote down. */
export interface CorrectionFacts {
  id: string;
  version: number;
  from: Holder;
  to: Holder;
  /** Those of the two whose names are known, by id. */
  names: Readonly<Record<string, Choice>>;
  happenedAt: number;
  evidence: string;
  hasAskedBuyer: boolean;
  isMade: boolean;
  /** Whoever would have it has no work phone in use, so they cannot pass it on. */
  takerHasNoPhone: boolean;
  /** How many corrections whoever asked wanted in the last 30 days. Null when nobody can tell. */
  askedLately: number | null;
}

/**
 * What the answer has to rest on. The server names only the id of a code, so the parcel is taken from
 * what the asker wrote and believed only once that parcel turns out to have this very code.
 */
export type Evidence =
  | { kind: "parcel"; story: ParcelStory }
  | { kind: "problem"; problem: ProblemDetails; story: ParcelStory | null }
  | {
      kind: "correction";
      correction: CorrectionFacts;
      story: ParcelStory | null;
      wait: Wait | null;
    }
  | { kind: "place"; place: PlaceFacts }
  | { kind: "setting"; setting: SettingFacts }
  | { kind: "role"; role: RoleFacts }
  | { kind: "notShown" }
  | { kind: "notNamed" }
  | { kind: "otherParcel" }
  | { kind: "unread" }
  /** The one who looks has opened as many parcels as one person may for now. */
  | ({ kind: "manyParcels" } & Wait);

export interface RequestDetails extends Request {
  asOf: number;
  evidence: Evidence;
}

export interface RequestPage {
  asOf: number;
  requests: readonly Request[];
  nextCursor: string | null;
}

export interface RequestFilter {
  group: RequestGroup;
  status: RequestStatus;
}

/** The correction that an agreement is about. */
export interface CorrectionStep {
  id: string;
  version: number;
}

export interface Answer {
  id: string;
  version: number;
  /** Set to put a correction on the record as soon as two people agree. */
  correction?: CorrectionStep;
}

/** Every call rejects with ApiFailure. */
export interface ApprovalsPort {
  list: (filter: RequestFilter, cursor: string | null, signal: AbortSignal) => Promise<RequestPage>;
  load: (group: RequestGroup, id: string, signal: AbortSignal) => Promise<RequestDetails>;
  contact: ReadContact;
  approve: (group: RequestGroup, answer: Answer, key: string) => Promise<unknown>;
  decline: (group: RequestGroup, answer: Answer, key: string) => Promise<unknown>;
  /** Puts a correction on the record that two people agreed to earlier. */
  correct: (approvalId: string, correction: CorrectionStep, key: string) => Promise<unknown>;
}
