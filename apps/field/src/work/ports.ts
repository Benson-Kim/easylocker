import type { ParcelSize } from "@easylocker/rules";

import type { Position, StopReason } from "../offline/wire/payloads";
import type { KnownParcel } from "../server/fetchCodes";
import type { Answer } from "./answer";
import type { ShopPort } from "./shopPorts";

export interface Place {
  readonly name: string;
  readonly directions: string | null;
  readonly pin: { readonly position: Position; readonly checkedBy: string | null } | null;
  readonly opensAtMs: number | null;
}

/** Where the recipient pays. The money never passes through the rider or the platform. */
export interface PayToSeller {
  readonly amount: string;
  /** A till, or the seller's Pochi la Biashara, which looks like a phone number. */
  readonly kind: "TILL" | "POCHI";
  readonly number: string;
  readonly name: string;
}

export interface JobParcel {
  readonly parcelId: string;
  readonly trackingNumber: string;
  readonly contents: string | null;
  readonly booked: { readonly name: string; readonly size: ParcelSize } | null;
  readonly blockedBy: "FEE" | "FIRST_PARCEL" | null;
  /** The seller marked it at booking: nobody opens it before the hand-over. */
  readonly isSealed: boolean;
}

export interface Job {
  readonly id: string;
  readonly kind: "COLLECT" | "DELIVER";
  readonly person: string;
  readonly place: Place;
  readonly parcels: readonly JobParcel[];
  readonly byMs: number | null;
  readonly payToSeller: PayToSeller | null;
  readonly change:
    | { readonly kind: "MOVED"; readonly to: Place; readonly atMs: number }
    | { readonly kind: "CANCELLED"; readonly takeTo: string; readonly atMs: number }
    | null;
}

/** One stop of a trip. It stays on the trip after its job has ended, so that the day adds up. */
export interface TripStop {
  readonly jobId: string;
  readonly person: string;
  readonly area: string;
  readonly byMs: number | null;
  readonly parcels: readonly KnownParcel[];
  /** The server has heard that it is over, also from another phone. */
  readonly isDone: boolean;
}

/** One load that leaves a hub. A rider can have several in a day, one after the other. */
export interface Trip {
  readonly id: string;
  /** Its place in the day: 1, 2, 3. */
  readonly number: number;
  /** Grows with every change, so that a phone that was offline knows that something is new. */
  readonly version: number;
  readonly from: string;
  readonly leaveByMs: number | null;
  readonly isCancelled: boolean;
  readonly stops: readonly TripStop[];
  /** Whoever plans the load knows the box and the parcels. Null when nobody has worked it out. */
  readonly fit: "FITS" | "TIGHT" | "TOO_MUCH" | null;
}

export interface Offer {
  readonly id: string;
  readonly job: Job;
  readonly from: string;
  readonly distanceKm: number | null;
  /** Null for a rider who is paid by the shift. */
  readonly pay: string | null;
  readonly payWhenNobodyAnswers: string | null;
  readonly answerByMs: number;
  readonly isGiven: boolean;
}

export type OfferAnswer = "YOURS" | "TAKEN" | "TOO_LATE";
export type DeclineReason = "VEHICLE" | "ILL" | "TOO_FAR" | "DOES_NOT_FIT" | "OTHER";

export interface Work {
  readonly jobs: readonly Job[];
  readonly offers: readonly Offer[];
  /** Left out by a server that plans no trips. Then the day is one list of jobs. */
  readonly trips?: readonly Trip[];
  /** Why no new job may be taken, such as a paper that ran out. */
  readonly blocked: { readonly paper: string; readonly sinceMs: number } | null;
}

export interface JobsPort {
  work(): Promise<Answer<Work>>;
  accept(offerId: string, idempotencyKey: string): Promise<Answer<OfferAnswer>>;
  decline(offerId: string, idempotencyKey: string): Promise<Answer<true>>;
  /** Says that this trip will not be ridden today, so that someone else gets it. */
  giveTripBack(tripId: string, key: string): Promise<Answer<true>>;
  giveBack(jobId: string, reason: DeclineReason, idempotencyKey: string): Promise<Answer<true>>;
}

export interface Shift {
  readonly state: "OFF" | "ON" | "BREAK" | "ELSEWHERE" | "NOT_ENDED";
  readonly startedAtMs: number | null;
  readonly plannedEndMs: number | null;
  readonly jobs: number;
  readonly area: string;
  readonly delivered: number;
  readonly handedIn: number;
  readonly notDelivered: number;
}

export type ShiftStep = "START" | "BREAK" | "RESUME" | "END";

export interface ShiftPort {
  read(): Promise<Answer<Shift>>;
  step(step: ShiftStep, idempotencyKey: string, statedEndMs?: number): Promise<Answer<Shift>>;
}

export interface Notice {
  readonly id: string;
  readonly kind: "MONEY" | "PLACE" | "RECORD" | "PAPER" | "JOB";
  readonly title: string;
  readonly line: string;
  readonly atMs: number;
  readonly isNew: boolean;
  readonly parcelId: string | null;
}

export interface NoticesPort {
  list(): Promise<Answer<readonly Notice[]>>;
}

export type Told = "GAVE_WITH_CODE" | "LEFT_AT_SHOP" | "STILL_HAVE_IT" | "DO_NOT_KNOW";

export type AlarmKind = "UNSAFE" | "ROBBED" | "ACCIDENT";

/** Things a rider tells support. None of them moves a parcel. */
export interface TellPort {
  mySide(sequence: number, told: Told, words: string, key: string): Promise<Answer<true>>;
  missing(parcelId: string, lastSeen: string, key: string): Promise<Answer<string>>;
  /** Reaches a person at once. It goes past the records that wait, because it is not one of them. */
  alarm(kind: AlarmKind, key: string): Promise<Answer<true>>;
  copyOfMyRecords(key: string): Promise<Answer<true>>;
}

export interface CodesPort {
  /** Sends the code again to the phone on the parcel, never to another number. */
  resend(parcelId: string, key: string): Promise<Answer<true>>;
}

export interface CallsPort {
  /** A number that hides both sides. */
  numberFor(jobId: string): Promise<Answer<string>>;
}

/** Why a visit is not simply due. `OTHER` is a word of a later server. */
export const LACKS = [
  "LEFT_EARLY",
  "NO_CLAIM",
  "NOT_SAID",
  "WAIT",
  "CALLS",
  "FAR",
  "HANDED_ON",
  "ONE_STOP",
  "OTHER",
] as const;

export const VISIT_PAYS = ["DUE", "LOOK", "NOT_DUE", "WITH_STOP", "WITH_ANOTHER"] as const;

/** One stop where nobody took the parcel, as the server has it and as it counts. Never an amount. */
export interface KeptVisit {
  readonly id: string;
  readonly parcelId: string;
  readonly reason: StopReason | "REFUSED" | "OTHER";
  readonly arrivedAtMs: number | null;
  readonly endedAtMs: number;
  readonly waitedMs: number | null;
  readonly calls: number | null;
  readonly distanceM: number | null;
  readonly pay: (typeof VISIT_PAYS)[number];
  /** The visit that counts for this one too. */
  readonly paidWith: string | null;
  readonly missing: readonly (typeof LACKS)[number][];
  readonly decidedAtMs: number | null;
  readonly decidedBecause: string | null;
}

/** What a rider does before they leave. The server judges by the same numbers. */
export interface VisitTerms {
  readonly waitMs: number;
  readonly calls: number;
  readonly sellerAnswerMs: number;
  readonly nearM: number;
}

export interface VisitsPort {
  list(): Promise<Answer<readonly KeptVisit[]>>;
  terms(): Promise<Answer<VisitTerms>>;
}

export interface ServerWork {
  /** Whether a rider may record that a parcel came back into their hand at a door. */
  readonly canTakeBackAtDoor: boolean;
  readonly jobs: JobsPort;
  readonly shift: ShiftPort;
  readonly notices: NoticesPort;
  readonly tell: TellPort;
  readonly codes: CodesPort;
  readonly calls: CallsPort;
  /** Null asks the server that this build names. */
  readonly shop: ShopPort | null;
  /** Null asks the server that this build names. */
  readonly visits: VisitsPort | null;
}
