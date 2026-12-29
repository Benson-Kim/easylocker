import type { Span } from "../../lib/format/openingHours";
import type { Money } from "../../lib/format/values";

/**
 * How well this browser has shown whose parcel it is.
 * `link`: it holds a link that another phone opened first, so it sees that a parcel exists.
 * `reader`: it opened the link first, so it may read, and gives the last digits before a change.
 * `owner`: it gave the last digits of the phone the parcel was sent to.
 */
export type Standing = "nobody" | "link" | "reader" | "owner";

export const PARCEL_STATUSES = [
  "BOOKED",
  "READY",
  "IN_TRANSIT",
  "AT_HUB",
  "OUT_FOR_DELIVERY",
  "AT_POINT",
  "DELIVERED",
  "DISPUTED",
  "EXPIRED",
  "RETURNING",
  "RETURNED",
  "IN_CUSTODY",
  "CANCELLED",
  "LOST",
  "DAMAGED",
  "DISPOSED",
  "UNKNOWN",
] as const;
export type ParcelStatus = (typeof PARCEL_STATUSES)[number];

export type Match =
  | { kind: "matched" }
  /** The same answer for a number that does not exist and for digits that do not belong to it. */
  | { kind: "noMatch"; triesLeft: number }
  | { kind: "locked"; until: number };

export interface Shop {
  name: string;
  area: string;
  landmark: string | null;
}

export interface DoorAddress {
  area: string;
  near: string;
}

/**
 * One day at a shop, as `2026-01-01`. No hours means closed all day. More than one means a pause,
 * or a night that the server cut at midnight.
 */
export interface ShopDay {
  date: string;
  hours: readonly Span[];
  isHoliday: boolean;
}

export type HistoryKind =
  | "BOOKED"
  | "COLLECTED"
  | "AT_HUB"
  | "LEFT_FOR"
  | "AT_POINT"
  | "WITH_RIDER"
  | "TRIED"
  | "REFUSED"
  | "HANDED_OVER"
  | "REPORTED"
  | "TIME_ENDED"
  | "LEFT_FOR_SELLER"
  | "BACK_WITH_SELLER"
  | "IN_CUSTODY"
  | "CANCELLED"
  | "LOST"
  | "DAMAGED"
  | "DISPOSED";

export interface HistoryStep {
  kind: HistoryKind;
  at: number;
  /** Where it happened. */
  town: string | null;
  /** The shop, or the town it left for. */
  place: string | null;
  /** Only one side of the hand-off has recorded it. */
  isBeingConfirmed: boolean;
}

export type MissedReason =
  | "NO_ANSWER"
  | "NOT_FOUND"
  | "REFUSED"
  | "NOT_SAFE"
  | "PLACE_CLOSED"
  | "SELLER_SILENT"
  | "LEFT_EARLY";

export type Destination =
  { kind: "shop"; shop: Shop; days: readonly ShopDay[] } | { kind: "door"; address: DoorAddress };

export interface Parcel {
  asOf: number;
  number: string;
  seller: string;
  contents: string;
  status: ParcelStatus;
  destination: Destination | null;
  toPay: Money | null;
  /** They said that they paid it, and the seller has not said yes yet. Nobody pays twice. */
  saidPaid: Money | null;
  expectedOn: number | null;
  isLate: boolean;
  /** Null as well while the time stands still. */
  collectBy: number | null;
  /** When this person said that the parcel is theirs. */
  acceptedAt: number | null;
  /** What waits for this person's answer before the parcel moves on. */
  question: "SHOP_FULL" | "ADDRESS" | null;
  riderName: string | null;
  missed: { at: number; reason: MissedReason; hasCallRecord: boolean } | null;
  /** Set when the shop has been silent for so long that the news is old. */
  shopSilentSince: number | null;
  /** The shop can give nothing out now, so nobody should go there. */
  isShopOut: boolean;
  /** Nobody is given it before a person has checked, so nobody should go there. */
  isCodeLocked: boolean;
  /** When whoever holds it wrote down that this person does not want it. */
  refusedAt: number | null;
  hasReport: boolean;
  history: readonly HistoryStep[];
}

/** All that a phone sees before it has shown whose parcel it is. */
export interface Glimpse {
  asOf: number;
  progress: "moving" | "waiting" | "ended";
}

export interface Collection {
  asOf: number;
  number: string;
  seller: string;
  shop: Shop;
  days: readonly ShopDay[];
  /** Null while the time stands still. Then `daysLeft` is what is left of it. */
  collectBy: number | null;
  daysLeft: number | null;
  /** The last day moved because the shop was closed. */
  isLaterForClosing: boolean;
  toPay: Money | null;
  saidPaid: Money | null;
  isCodeLocked: boolean;
  mayLookInside: boolean;
  trouble:
    | { kind: "noNetwork"; heardAt: number }
    | { kind: "outOfUse"; since: number; daysLeft: number }
    | null;
  mayAskForTime: boolean;
  maySendSomeone: boolean;
}

export type CodeState =
  | { kind: "ready" }
  /** `isNew` when the code before it has stopped working. */
  | {
      kind: "sent";
      at: number;
      isNew: boolean;
      isForShop: boolean;
      /** What the network said about it. */
      arrival: "arrived" | "failed" | "notSaid";
    }
  | { kind: "tooOften"; times: number; per: "hour" | "day"; againAt: number }
  | { kind: "locked" }
  | { kind: "notYet" }
  | { kind: "cannotSend"; reference: string; at: number };

export type Refusal =
  | { kind: "open"; number: string; seller: string; contents: string }
  | { kind: "refused"; number: string; seller: string; at: number }
  | { kind: "tooLate"; seller: string }
  | { kind: "alreadyCancelled"; at: number }
  | { kind: "unknown"; sentAt: number; reference: string };

export type OptionalMessage = "leaves" | "reminder" | "collected";

export interface Preferences {
  language: "en" | "sw";
  wanted: readonly OptionalMessage[];
  savedAt: number | null;
}

export type SentKind =
  | "BOOKED"
  | "LEFT_SELLER"
  | "ADDRESS_QUESTION"
  | "RIDER_COMING"
  | "CAN_COLLECT"
  | "CODE_AGAIN"
  | "REMINDER"
  | "MORE_TIME"
  | "QUESTION"
  | "NOT_DELIVERED"
  | "COLLECTED"
  | "REPORT"
  | "OTHER";

/** What we sent about the parcel. Never the text, because one of them held the code. */
export interface SentMessages {
  number: string;
  seller: string;
  sent: readonly { at: number; kind: SentKind }[];
  waitingAt: { shop: string; collectBy: number } | null;
}

export type DoorPlace =
  | {
      kind: "asking";
      seller: string;
      address: DoorAddress;
      hasPin: boolean;
      lastTime: { at: number } | null;
    }
  | { kind: "confirmed"; address: DoorAddress }
  | { kind: "riderLeft"; address: DoorAddress; riderName: string; riderPhone: string };

export interface TypedAddress extends DoorAddress {
  position: { latitude: number; longitude: number } | null;
}

export interface Rider {
  name: string;
  /** A small picture written into the page as a `data:` address, so it has no link to share. */
  photo: string | null;
  vehicle: "MOTORCYCLE" | "BICYCLE" | "VAN" | "ON_FOOT";
  carrier: string;
  lastArea: string;
  lastSeenAt: number;
  /** A number that works for this delivery only. Never the rider's own. */
  phone: string;
}

export type RiderVisit =
  | {
      kind: "coming";
      asOf: number;
      number: string;
      seller: string;
      rider: Rider;
      address: DoorAddress;
      toPay: Money | null;
      riderBefore: string | null;
      spot: { words: string; sentAt: number; isSeen: boolean } | null;
    }
  | { kind: "notComing"; riderName: string; hub: string; at: number };

export type MissedVisit =
  | {
      kind: "choosing";
      reason: MissedReason;
      riderName: string;
      seller: string;
      address: DoorAddress;
      at: number;
      until: number | null;
      waitedMinutes: number | null;
      /** Null when no call is on record. */
      calls: number | null;
      isCounted: boolean;
      tries: number;
      triesLeft: number;
      nextTryOn: number;
      /** This person said that nobody came or called. */
      denied: { at: number; report: string } | null;
    }
  | { kind: "again"; on: number; address: DoorAddress; report: string | null }
  | { kind: "goesBack"; seller: string; town: string; saidAt: number }
  | { kind: "noneLeft"; seller: string; town: string; tries: number };

export type MissedAnswer = "tryAgain" | "riderDidNotCome" | "didNotRefuse" | "wantIt" | "refused";

export interface ShopOption {
  id: string;
  name: string;
  area: string;
  metres: number;
  /** Today's, as in `ShopDay`. */
  hours: readonly Span[];
  staffedBy: "SHOP" | "BUS_COMPANY";
}

export type OtherPlace =
  | {
      kind: "asking";
      reason: "SHOP_FULL" | "SHOP_CLOSED" | "PERSON_ASKED" | "FROM_DOOR";
      seller: string;
      /** The shop it was going to, or what is near the door. */
      from: string;
      hub: string | null;
      toPay: Money | null;
      askedOn: readonly number[];
      justFilledUp: string | null;
      options: readonly [ShopOption, ...ShopOption[]];
    }
  | {
      kind: "moving";
      to: ShopOption;
      from: string;
      town: string;
      saidAt: number;
      isFromDoor: boolean;
    }
  | { kind: "kept"; hub: string; shop: string; askAgainOn: number }
  | { kind: "noPlace"; hub: string }
  | { kind: "arrived"; shop: string };

/** The shop someone said yes to, or what happens without a yes. */
export type PlaceAnswer = { shop: string } | "keep" | "sendBack";

export type MoreTime =
  | { kind: "offer"; shop: string; lastDay: number; newLastDay: number }
  | { kind: "given"; shop: string; until: number }
  | { kind: "noSpace"; shop: string; lastDay: number }
  | { kind: "mostGiven"; seller: string; lastDay: number }
  | { kind: "passed"; shop: string; endedAt: number }
  | { kind: "paused"; shop: string; daysLeft: number };

export type SomeoneElse =
  | { kind: "nobody"; number: string; removed: { name: string; at: number } | null }
  | { kind: "allowed"; number: string; name: string; shop: string; until: number }
  | { kind: "collected"; name: string; at: number };

export interface SellerPayment {
  asOf: number;
  seller: string;
  at: "shop" | "door";
  amount: Money;
  till: string;
  /** The name M-Pesa shows. Null while nobody has checked it. */
  tillName: string | null;
  status: "EXPECTED" | "CLAIMED_PAID" | "CONFIRMED" | "DISPUTED" | "WAIVED";
  claim: { at: number; remindAt: number; waitUntil: number; supportAsksAt: number } | null;
  answeredAt: number | null;
}

export const REPORT_KINDS = [
  "NOT_RECEIVED",
  "WRONG_OR_EMPTY",
  "DAMAGED",
  "CANNOT_COLLECT",
  "PAYMENT",
  "OTHER",
] as const;
export type ReportKind = (typeof REPORT_KINDS)[number];

export const PAYMENT_TROUBLES = ["SELLER_SAYS_NO", "WRONG_TILL", "ASKED_FOR_MORE"] as const;
export type PaymentTrouble = (typeof PAYMENT_TROUBLES)[number];

export type ReportStatus = "OPEN" | "IN_PROGRESS" | "WAITING_FOR_YOU" | "ANSWERED" | "CLOSED";

export interface Reporting {
  seller: string;
  handedOver: { at: number; shop: string; town: string } | null;
  /** The report that is open already, or the one just sent. */
  open: { number: string; at: number; status: ReportStatus } | null;
  /** Set when the parcel can no longer go back to the shop as proof. */
  daysSinceCollected: number | null;
}

export interface NewReport {
  kind: ReportKind;
  words: string;
  trouble: PaymentTrouble | null;
  mpesaNumber: string | null;
  photos: readonly File[];
}

export interface ReportEntry {
  by: "you" | "us";
  at: number;
  words: string;
  photos: number;
}

export interface MyReport {
  asOf: number;
  number: string;
  parcelNumber: string;
  kind: ReportKind;
  status: ReportStatus;
  /** What we ask, what we answered or how it ended, in a line and a sentence. */
  summary: { title: string; body: string; question: string | null } | null;
  closedAt: number | null;
  addedAt: number | null;
  entries: readonly ReportEntry[];
}

/**
 * What the server has to offer a person with no account. Every call rejects with RecipientFailure.
 * The key makes a repeated write do nothing twice.
 */
export interface RecipientPort {
  standing: () => Promise<Standing>;
  /**
   * Opens the link this page was reached by. Only after a press: message apps load pages by
   * themselves, and whoever is first may read. False when the link does not work.
   */
  openLink: (key: string) => Promise<boolean>;
  findParcel: (asked: { number: string; lastDigits: string }) => Promise<Match>;
  /** Once it matches, `standing` says so at once, within the same visit. */
  proveItIsMe: (asked: { lastDigits: string }) => Promise<Match>;
  glimpse: () => Promise<Glimpse>;

  parcel: () => Promise<Parcel>;
  acceptParcel: (key: string) => Promise<void>;
  collection: () => Promise<Collection>;
  code: () => Promise<CodeState>;
  sendCode: (key: string) => Promise<void>;
  refusal: () => Promise<Refusal>;
  refuseParcel: (key: string) => Promise<void>;
  preferences: () => Promise<Preferences>;
  savePreferences: (wanted: Omit<Preferences, "savedAt">, key: string) => Promise<void>;
  /** Null when no parcel is open in this browser. */
  sentMessages: () => Promise<SentMessages | null>;

  doorPlace: () => Promise<DoorPlace>;
  confirmDoor: (which: "given" | "lastTime", key: string) => Promise<void>;
  correctDoor: (address: TypedAddress, key: string) => Promise<void>;
  riderVisit: () => Promise<RiderVisit>;
  proposeSpot: (words: string, key: string) => Promise<void>;
  missedVisit: () => Promise<MissedVisit>;
  answerMissed: (answer: MissedAnswer, key: string) => Promise<void>;
  otherPlace: () => Promise<OtherPlace>;
  answerPlace: (answer: PlaceAnswer, key: string) => Promise<void>;
  moreTime: () => Promise<MoreTime>;
  askForTime: (key: string) => Promise<void>;
  someoneElse: () => Promise<SomeoneElse>;
  allowSomeone: (name: string, key: string) => Promise<void>;
  removeSomeone: (key: string) => Promise<void>;

  sellerPayment: () => Promise<SellerPayment>;

  reporting: () => Promise<Reporting>;
  /**
   * What became of a write that got no answer. `never` is a promise: the server has not taken it
   * and will not, however late it arrives. Only then may the same thing be sent under a new key.
   */
  whatBecameOf: (key: string) => Promise<"done" | "never">;
  sendReport: (report: NewReport, key: string) => Promise<void>;
  myReport: () => Promise<MyReport>;
  addToReport: (note: { words: string; photos: readonly File[] }, key: string) => Promise<void>;
  answerReport: (isSettled: boolean, key: string) => Promise<void>;
}

export type FailureKind =
  /** Nothing was changed. */
  | "failed"
  /** A write was sent and no answer came. The same key may be sent again. */
  | "noAnswer"
  /** The server cannot do this yet. */
  | "notAvailable"
  /** What the page is about, or what it offered, is no longer so. The parcel is read again. */
  | "changed";

export class RecipientFailure extends Error {
  override readonly name = "RecipientFailure";
  constructor(
    readonly kind: FailureKind,
    readonly reference: string | null = null,
  ) {
    super(kind);
  }
}
