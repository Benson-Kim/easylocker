import type { Span } from "../../lib/format/openingHours";
import type { Money } from "../../lib/format/values";
import type { Language } from "../../lib/i18n/translate";

/**
 * How well this browser has shown whose parcel it is.
 * `link`: it holds a link that another phone opened first, so it sees that a parcel exists.
 * `reader`: it opened the link first, so it may read, and gives the last digits before a change.
 * `owner`: it gave the last digits of the phone the parcel was sent to.
 * `holder`: it typed a code we sent to that phone, so it may decide what costs the parcel.
 */
export type Standing = "nobody" | "link" | "reader" | "owner" | "holder";

/** What somebody wants to do that needs the phone. The SMS names it. */
export type Wish = "refuse" | "otherCollector" | "see";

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
  | "REFUSAL_DENIED"
  | "REFUSAL_TRUE"
  | "WANTED_AFTER_ALL"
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

/** Seller and goods are null when the seller asked for it and the phone was not checked yet. */
export interface Parcel {
  asOf: number;
  number: string;
  seller: string | null;
  contents: string | null;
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
  /** It is not wanted, by what was said. It says more than the status does. */
  refusal: {
    at: number;
    /**
     * `told`: whoever holds the parcel wrote it. `yours`: they said so here.
     * `doubt`: nobody could show it. `denied`: they said that it is not so. Both wait for a person.
     * `upheld`: a person found out that it is so.
     */
    kind: "told" | "yours" | "doubt" | "denied" | "upheld";
    /** Until then it goes nowhere, as our SMS promised. Null when no such moment was said. */
    objectUntil: number | null;
    mayDeny: boolean;
  } | null;
  hasReport: boolean;
  /** The pages about a door, a rider or another place, once the server can answer them. */
  canOpen: Readonly<Record<"place" | "missed" | "rider", boolean>>;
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
  seller: string | null;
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
  | {
      kind: "open";
      at: "seller" | "shop";
      number: string;
      seller: string | null;
      contents: string | null;
    }
  /** `isSent` when it had left already, so it goes back. */
  | { kind: "refused"; number: string; seller: string | null; at: number; isSent: boolean }
  | { kind: "tooLate"; seller: string | null }
  | { kind: "alreadyCancelled"; at: number }
  | { kind: "unknown"; sentAt: number; reference: string };

export type OptionalMessage = "leaves" | "reminder" | "late";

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
  | "PAYMENT"
  | "LATE"
  | "GOES_BACK"
  | "REFUSED"
  | "NOT_SENT"
  | "OTHER_COLLECTOR"
  | "TAKEN"
  | "PHONE_CHECK"
  | "SHOP_OUT"
  | "CODE_LOCKED"
  | "OTHER";

/** What we sent about the parcel. Never the text, because one of them held the code. */
export interface SentMessages {
  number: string;
  seller: string | null;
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
  /** `seen` is the last day in the words of the server. It goes back with the press. */
  | {
      kind: "offer";
      shop: string;
      lastDay: number;
      newLastDay: number;
      timesLeft: number;
      wasGiven: boolean;
      seen: string;
    }
  | { kind: "noSpace"; shop: string; lastDay: number; wasGiven: boolean }
  | { kind: "closing"; shop: string; lastDay: number; wasGiven: boolean }
  | { kind: "mostGiven"; shop: string; seller: string | null; lastDay: number; wasGiven: boolean }
  | { kind: "passed"; shop: string; endedAt: number }
  | { kind: "paused"; shop: string; daysLeft: number }
  | { kind: "notThere" }
  | { kind: "goesBack"; seller: string | null }
  | { kind: "refused"; shop: string }
  | { kind: "inDoubt" };

export type SomeoneElse =
  /** `isCodeNew` when the one who was named can do nothing with the code they know. */
  | { kind: "nobody"; number: string; removed: { at: number; isCodeNew: boolean } | null }
  /** `until` is null before it is there, and while the time stands still. */
  | { kind: "allowed"; number: string; name: string; shop: string; until: number | null };

/** Where a seller is paid. The name is what the seller typed: nobody checked it. */
export interface PayTo {
  kind: "till" | "pochi";
  /** Null for a phone number. Whoever has the parcel shows it. */
  number: string | null;
  endsIn: string;
  name: string | null;
}

export interface PaymentClaim {
  at: number;
  /** Null while nobody at the seller was reached. */
  askedAt: number | null;
  remindedAt: number | null;
  remindAt: number;
  waitUntil: number;
  supportAsksAt: number;
  /** We stopped waiting for the seller, so the days count again. */
  isWaitOver: boolean;
}

export interface SellerPayment {
  asOf: number;
  seller: string | null;
  at: "shop" | "door";
  amount: Money;
  /** `now` while the parcel can be given to them. */
  when: "notYet" | "now" | "over";
  /** Where to pay would tell who the seller is, so the phone is checked first. */
  isNameWithheld: boolean;
  /** Only `now`, and never once they said that they paid. */
  payTo: PayTo | null;
  status: "EXPECTED" | "CLAIMED_PAID" | "CONFIRMED" | "DISPUTED" | "WAIVED";
  claim: PaymentClaim | null;
  answeredAt: number | null;
  maySayPaid: boolean;
  /** Null while the time stands still, and when it is not at a shop. */
  lastDay: number | null;
  /** The parcel never came to them, and the seller may have the money. */
  moneyBack: { saidRepaidAt: number | null; isSettled: boolean } | null;
}

export const REPORT_KINDS = [
  "NOT_RECEIVED",
  "WRONG_OR_EMPTY",
  "DAMAGED",
  "NOT_ORDERED",
  "CANNOT_COLLECT",
  "PAYMENT",
  "OTHER",
] as const;
export type ReportKind = (typeof REPORT_KINDS)[number];

export const PAYMENT_TROUBLES = [
  "SELLER_SAYS_NO",
  "SELLER_IS_SILENT",
  "WRONG_TILL",
  "ASKED_FOR_MORE",
] as const;
export type PaymentTrouble = (typeof PAYMENT_TROUBLES)[number];

export type ReportStatus =
  | "OPEN"
  | "IN_PROGRESS"
  | "WAITING_FOR_YOU"
  | "ANSWERED"
  | "CLOSED"
  /** The server says something this page has no words for. */
  | "UNKNOWN";

export interface Reporting {
  seller: string | null;
  /** Null while nobody was given it. The place is null at a door. */
  handedOver: { at: number; place: string | null } | null;
  /** The one that is not closed yet, such as the one just sent. */
  open: {
    /** Only for the browser that sent it, and for whoever holds the phone. */
    number: string | null;
    at: number;
    status: ReportStatus;
    readBy: number | null;
    isSellerTold: boolean;
  } | null;
}

export interface NewReport {
  kind: ReportKind;
  words: string;
  trouble: PaymentTrouble | null;
  mpesaNumber: string | null;
  photos: readonly File[];
  maySellerSee: boolean;
}

/** A photo the server cannot use. Nothing was sent then. */
export interface PhotoTrouble {
  why: "kind" | "large";
  name: string;
}

export type EntryKind = "opened" | "added" | "objected" | "settled" | "question" | "answer";

export interface ReportEntry {
  kind: EntryKind;
  isOurs: boolean;
  at: number;
  words: string;
  photos: number;
}

export interface MyReport {
  asOf: number;
  number: string;
  parcelNumber: string;
  seller: string | null;
  kind: ReportKind;
  trouble: PaymentTrouble | null;
  status: ReportStatus;
  /** While it is with us: until then a person has read it. */
  readBy: number | null;
  /** While it is with them: then it goes on without them. */
  waitsUntil: number | null;
  hasObjected: boolean;
  isSellerTold: boolean;
  maySellerSee: boolean;
  photosGoneAt: number | null;
  closedAt: number | null;
  wasSilent: boolean;
  /** The newest first. */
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
  /**
   * Sends a code to the phone of the parcel, in the language of the page they type it on. It never
   * says whether one was sent.
   */
  askForProof: (asked: { wish: Wish; language: Language }, key: string) => Promise<void>;
  proveThePhone: (asked: { code: string }) => Promise<Match>;
  /** The same for a number that is locked. What it returns goes back with the code. */
  askToOpen: (asked: { number: string; language: Language }) => Promise<string>;
  openWithProof: (asked: { asked: string; code: string }) => Promise<Match>;

  parcel: () => Promise<Parcel>;
  acceptParcel: (key: string) => Promise<void>;
  collection: () => Promise<Collection>;
  code: () => Promise<CodeState>;
  sendCode: (key: string) => Promise<void>;
  refusal: () => Promise<Refusal>;
  refuseParcel: (why: "notOrdered" | "changedMind", key: string) => Promise<void>;
  /** Somebody else wrote that it is not wanted, and that is not so. */
  denyRefusal: (key: string) => Promise<void>;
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
  /** The same day twice gives time once. `changed` when nothing was given and the page says why. */
  askForTime: (seen: string, key: string) => Promise<"given" | "changed">;
  someoneElse: () => Promise<SomeoneElse>;
  allowSomeone: (name: string, key: string) => Promise<"saved" | "notAName" | "tooOften">;
  removeSomeone: (key: string) => Promise<void>;

  sellerPayment: () => Promise<SellerPayment>;
  /** Their word only. The seller is asked, and nothing is handed over for it. */
  sayPaid: (key: string) => Promise<void>;

  reporting: () => Promise<Reporting>;
  /**
   * What became of a write that got no answer. `never` is a promise: the server has not taken it
   * and will not, however late it arrives. Only then may the same thing be sent under a new key.
   */
  whatBecameOf: (key: string) => Promise<"done" | "never">;
  sendReport: (report: NewReport, key: string) => Promise<PhotoTrouble | null>;
  /** Null until they have shown that they hold the phone: others know the number and digits too. */
  myReport: () => Promise<MyReport | null>;
  addToReport: (
    note: { words: string; photos: readonly File[] },
    key: string,
  ) => Promise<PhotoTrouble | null>;
  answerReport: (isSettled: boolean, key: string) => Promise<void>;
  letSellerSee: (maySee: boolean, key: string) => Promise<void>;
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
