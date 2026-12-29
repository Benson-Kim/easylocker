import type { MyParcel } from "@easylocker/contracts";

import { moneyFromApi } from "../../lib/format/amount";
import {
  type CodeState,
  type Collection,
  type Destination,
  type HistoryStep,
  type MissedReason,
  type EntryKind,
  type MoreTime,
  type MyReport,
  type OptionalMessage,
  type Parcel,
  type ParcelStatus,
  type PaymentTrouble,
  type Preferences,
  RecipientFailure,
  type Refusal,
  type Reporting,
  type ReportKind,
  type ReportStatus,
  type SellerPayment,
  type SentKind,
  type SentMessages,
  type ShopDay,
  type SomeoneElse,
} from "./port";
import { noonOf } from "./words";

export type ParcelAnswer = MyParcel.SeeMyParcelMyParcelParcelGet.ResponseBody;
export type CodeAnswer = MyParcel.WhatBecameOfMyCodeMyParcelCodeGet.ResponseBody;
export type CollectorAnswer = MyParcel.WhoElseMayCollectMyParcelCollectorGet.ResponseBody;
export type MoreTimeAnswer = MyParcel.WhetherThereIsMoreTimeMyParcelMoreTimeGet.ResponseBody;
export type PaymentAnswer = MyParcel.WhatIPayTheSellerMyParcelPaymentGet.ResponseBody;
export type SentAnswer = MyParcel.WhatWeSentMyParcelMessagesGet.ResponseBody;
export type ChosenAnswer = MyParcel.WhichMessagesIWantMyParcelPreferencesGet.ResponseBody;
export type KnownReportAnswer = MyParcel.WhetherThereIsAReportMyParcelReportsGet.ResponseBody;
export type MyReportAnswer = MyParcel.ReadMyReportMyParcelReportGet.ResponseBody;
export type SentReport = MyParcel.SayWhatIsWrongMyParcelReportsPost.RequestBody;
type Place = NonNullable<ParcelAnswer["place"]>;

const moment = (at: string | null | undefined) => (at ? Date.parse(at) : null);

const REASONS: Record<NonNullable<ParcelAnswer["missed"]>["reason"], MissedReason> = {
  NOT_ANSWERING: "NO_ANSWER",
  NOT_FOUND: "NOT_FOUND",
  UNSAFE: "NOT_SAFE",
  CLOSED: "PLACE_CLOSED",
  PAYMENT_NOT_ANSWERED: "SELLER_SILENT",
  LEFT_EARLY: "LEFT_EARLY",
};
const ON_ITS_WAY_BACK: readonly ParcelAnswer["status"][] = [
  "IN_TRANSIT",
  "AT_HUB",
  "AT_POINT",
  "IN_LOCKER",
  "EXPIRED",
];

function statusOf({ status, goes_back, is_in_doubt }: ParcelAnswer): ParcelStatus {
  if (goes_back && ON_ITS_WAY_BACK.includes(status)) return "RETURNING";
  if (is_in_doubt) return "UNKNOWN";
  return status === "IN_LOCKER" ? "AT_POINT" : status;
}

const daysOf = ({ days }: Place): ShopDay[] =>
  days.map(({ on, hours, is_unusual }) => ({ date: on, hours, isHoliday: is_unusual }));

const shopOf = ({ name, area, landmark }: Place) => ({ name, area, landmark });

const ANSWERS = ["REFUSED", "REFUSAL_DENIED", "REFUSAL_TRUE"];

/** The newest answer to a refusal decides, and until there is one, what was written down. */
function whatIsSaid(answer: ParcelAnswer): Parcel["refusal"] {
  const { refusal, refusal_in_doubt, object_until, steps } = answer;
  if (!refusal) return null;
  const newest = steps.find(({ kind }) => ANSWERS.includes(kind))?.kind;
  const kind = refusal.by_themselves
    ? "yours"
    : refusal_in_doubt
      ? newest === "REFUSAL_DENIED"
        ? "denied"
        : "doubt"
      : newest === "REFUSAL_TRUE"
        ? "upheld"
        : "told";
  return {
    at: Date.parse(refusal.at),
    kind,
    objectUntil: moment(object_until),
    mayDeny: kind === "told" || kind === "doubt",
  };
}

function destinationOf({ place, door }: ParcelAnswer): Destination | null {
  if (place) return { kind: "shop", shop: shopOf(place), days: daysOf(place) };
  return door ? { kind: "door", address: { area: door.area ?? "", near: door.near } } : null;
}

/** Where a step has no place of its own, the parcel's destination says where it led. */
function stepOf(
  { kind, at, spot, is_confirmed }: ParcelAnswer["steps"][number],
  to: string | null,
) {
  const isTowards = kind === "LEFT_FOR" || kind === "HANDED_OVER";
  return {
    kind,
    at: Date.parse(at),
    town: spot?.area ?? null,
    place: spot && kind !== "AT_HUB" ? spot.name : isTowards ? to : null,
    isBeingConfirmed: !is_confirmed,
  } satisfies HistoryStep;
}

function moneyOf({ money }: ParcelAnswer) {
  const amount = money && moneyFromApi(money.amount, money.currency);
  return {
    toPay: money?.state === "to_pay" ? amount : null,
    saidPaid: money?.state === "said_paid" ? amount : null,
  };
}

export function parcelFrom(answer: ParcelAnswer): Parcel {
  const { place, door, missed, wait, expected_on } = answer;
  const towards = place?.name ?? door?.area ?? null;
  return {
    asOf: Date.parse(answer.as_of),
    number: answer.number,
    seller: answer.seller,
    contents: answer.contents,
    status: statusOf(answer),
    destination: destinationOf(answer),
    ...moneyOf(answer),
    expectedOn: expected_on ? noonOf(expected_on) : null,
    isLate: answer.is_late,
    collectBy: moment(wait?.until),
    acceptedAt: moment(answer.accepted_at),
    question: null,
    riderName: null,
    missed: missed && {
      at: Date.parse(missed.at),
      reason: REASONS[missed.reason],
      hasCallRecord: false,
    },
    shopSilentSince: place?.is_silent ? moment(place.last_heard_at) : null,
    isShopOut: place !== null && !place.gives_out,
    isCodeLocked: answer.is_code_locked,
    refusal: whatIsSaid(answer),
    hasReport: answer.has_report,
    canOpen: { place: false, missed: false, rider: false },
    history: answer.steps.map((step) =>
      stepOf(step, step.kind === "HANDED_OVER" && !place ? null : towards),
    ),
  };
}

function troubleOf(place: Place, daysLeft: number | null, asOf: number): Collection["trouble"] {
  const heardAt = moment(place.last_heard_at);
  if (!place.gives_out) {
    return { kind: "outOfUse", since: moment(place.out_since) ?? asOf, daysLeft: daysLeft ?? 0 };
  }
  const isOutOfTouch = place.is_silent || place.out_since !== null;
  return isOutOfTouch && heardAt !== null ? { kind: "noNetwork", heardAt } : null;
}

/** Only while it waits there for this person. */
export function collectionFrom(answer: ParcelAnswer): Collection {
  const { place, wait } = answer;
  if (!place || !wait || statusOf(answer) !== "AT_POINT") throw new RecipientFailure("changed");
  const asOf = Date.parse(answer.as_of);
  return {
    asOf,
    number: answer.number,
    seller: answer.seller,
    shop: shopOf(place),
    days: daysOf(place),
    collectBy: moment(wait.until),
    daysLeft: wait.days_left,
    isLaterForClosing: false,
    ...moneyOf(answer),
    isCodeLocked: answer.is_code_locked,
    mayLookInside: !answer.is_sealed,
    trouble: troubleOf(place, wait.days_left, asOf),
    mayAskForTime: wait.until !== null,
    maySendSomeone: true,
  };
}

const ARRIVALS = { arrived: "arrived", failed: "failed", not_said: "notSaid" } as const;

export function codeFrom(answer: CodeAnswer): CodeState {
  const asOf = Date.parse(answer.as_of);
  switch (answer.kind) {
    case "sent":
      return {
        kind: "sent",
        at: moment(answer.sent_at) ?? asOf,
        isNew: answer.is_another ?? false,
        isForShop: answer.is_for_a_place ?? false,
        arrival: ARRIVALS[answer.arrival ?? "not_said"],
      };
    case "too_often":
      return {
        kind: "tooOften",
        times: answer.times ?? 0,
        per: answer.per ?? "day",
        againAt: moment(answer.again_at) ?? asOf,
      };
    case "not_yet":
      return { kind: "notYet" };
    case "cannot_send":
      return { kind: "cannotSend", reference: answer.reference ?? "", at: asOf };
    case "not_needed":
      throw new RecipientFailure("changed");
    default:
      return { kind: answer.kind };
  }
}

const BEFORE_IT_LEAVES: readonly ParcelAnswer["status"][] = ["BOOKED", "READY"];
const AT_ITS_SHOP: readonly ParcelAnswer["status"][] = ["AT_POINT", "IN_LOCKER"];
const ON_THE_ROAD: readonly ParcelAnswer["status"][] = ["IN_TRANSIT", "AT_HUB", "OUT_FOR_DELIVERY"];

/** What can still be refused here, or what came of it. Anything else is for the parcel's page. */
export function refusalFrom(answer: ParcelAnswer): Refusal {
  const { status, number, seller, contents, refusal, goes_back } = answer;
  const early = moment(answer.refused_early_at);
  if (early !== null) return { kind: "refused", number, seller, at: early, isSent: false };
  if (refusal?.by_themselves) {
    return { kind: "refused", number, seller, at: Date.parse(refusal.at), isSent: true };
  }
  if (refusal || goes_back) throw new RecipientFailure("changed");
  if (BEFORE_IT_LEAVES.includes(status)) {
    return { kind: "open", at: "seller", number, seller, contents };
  }
  if (AT_ITS_SHOP.includes(status)) return { kind: "open", at: "shop", number, seller, contents };
  if (ON_THE_ROAD.includes(status)) return { kind: "tooLate", seller };
  const cancelled = answer.steps.find(({ kind }) => kind === "CANCELLED");
  if (status === "CANCELLED" && cancelled) {
    return { kind: "alreadyCancelled", at: Date.parse(cancelled.at) };
  }
  throw new RecipientFailure("changed");
}

export function someoneFrom(answer: ParcelAnswer, collector: CollectorAnswer): SomeoneElse {
  const { number, place, wait } = answer;
  if (!collector.can_be_named || !place) throw new RecipientFailure("changed");
  if (collector.name !== null) {
    const until = moment(wait?.until);
    return { kind: "allowed", number, name: collector.name, shop: place.name, until };
  }
  const at = moment(collector.removed_at);
  const removed = at === null ? null : { at, isCodeNew: collector.code_was_replaced };
  return { kind: "nobody", number, removed };
}

/** A last day that is not known is on no page about more time. */
export function moreTimeFrom(answer: ParcelAnswer, more: MoreTimeAnswer): MoreTime {
  const { status, seller, place, wait } = answer;
  const { last_day, new_last_day, times_left, was_given: wasGiven, not_possible } = more;
  if (!place) throw new RecipientFailure("changed");
  const shop = place.name;
  if (last_day && new_last_day) {
    return {
      kind: "offer",
      shop,
      lastDay: Date.parse(last_day),
      newLastDay: Date.parse(new_last_day),
      timesLeft: times_left,
      wasGiven,
      seen: last_day,
    };
  }
  const lastDay = moment(wait?.until);
  switch (not_possible) {
    case "time_stands_still":
      return { kind: "paused", shop, daysLeft: wait?.days_left ?? 0 };
    case "goes_back":
      return status === "EXPIRED" && lastDay !== null
        ? { kind: "passed", shop, endedAt: lastDay }
        : { kind: "goesBack", seller };
    case "refused":
      return { kind: "refused", shop };
    case "in_doubt":
      return { kind: "inDoubt" };
    case "not_waiting":
      if (BEFORE_IT_LEAVES.includes(status) || ON_THE_ROAD.includes(status)) {
        return { kind: "notThere" };
      }
      break;
    case "place_is_full":
      if (lastDay !== null) return { kind: "noSpace", shop, lastDay, wasGiven };
      break;
    case "place_is_closing":
      if (lastDay !== null) return { kind: "closing", shop, lastDay, wasGiven };
      break;
    case "no_more_time":
      if (lastDay !== null) return { kind: "mostGiven", shop, seller, lastDay, wasGiven };
  }
  throw new RecipientFailure("changed");
}

const WHEN = { not_yet: "notYet", now: "now", over: "over" } as const;

export function paymentFrom(answer: ParcelAnswer, paid: PaymentAnswer): SellerPayment {
  const { claim, pay_to, money_back, status, when } = paid;
  const amount = moneyFromApi(paid.amount, paid.currency);
  if (!amount || (when === "over" && status === "EXPECTED")) throw new RecipientFailure("changed");
  return {
    asOf: Date.parse(paid.as_of),
    seller: answer.seller,
    at: answer.place ? "shop" : "door",
    amount,
    when: WHEN[when],
    isNameWithheld: paid.name_withheld,
    payTo: pay_to && {
      kind: pay_to.kind === "TILL" ? "till" : "pochi",
      number: pay_to.number,
      endsIn: pay_to.ends_in,
      name: pay_to.name,
    },
    status,
    claim: claim && {
      at: Date.parse(claim.at),
      askedAt: moment(claim.seller_asked_at),
      remindedAt: moment(claim.seller_reminded_at),
      remindAt: Date.parse(claim.remind_at),
      waitUntil: Date.parse(claim.wait_until),
      supportAsksAt: Date.parse(claim.support_asks_at),
      isWaitOver: claim.wait_ended_at !== null,
    },
    answeredAt: moment(paid.answered_at),
    maySayPaid: paid.may_say_paid,
    lastDay: moment(answer.wait?.until),
    moneyBack: money_back && {
      saidRepaidAt: moment(money_back.said_repaid_at),
      isSettled: money_back.settled_at !== null,
    },
  };
}

const SENT: Readonly<Record<string, SentKind>> = {
  coming: "LEFT_SELLER",
  code_at_shop: "CAN_COLLECT",
  code_for_door: "RIDER_COMING",
  code_replaced: "CODE_AGAIN",
  code_locked: "CODE_LOCKED",
  last_day: "REMINDER",
  late: "LATE",
  going_back: "GOES_BACK",
  refused: "REFUSED",
  not_sent: "NOT_SENT",
  other_collector: "OTHER_COLLECTOR",
  taken_by_another: "TAKEN",
  more_time: "MORE_TIME",
  phone_check: "PHONE_CHECK",
  place_out: "SHOP_OUT",
  pay_seller: "PAYMENT",
  payment_waits: "PAYMENT",
  payment_wait_ended: "PAYMENT",
  payment_came: "PAYMENT",
  payment_not_found: "PAYMENT",
  payment_waived: "PAYMENT",
  money_to_come_back: "PAYMENT",
  money_said_repaid: "PAYMENT",
};

export function sentFrom(answer: ParcelAnswer, sent: SentAnswer): SentMessages {
  const { number, seller, place, wait } = answer;
  const until = moment(wait?.until);
  const isThere = statusOf(answer) === "AT_POINT";
  return {
    number,
    seller,
    sent: sent.items.map(({ kind, at }) => ({ at: Date.parse(at), kind: SENT[kind] ?? "OTHER" })),
    waitingAt: place && until !== null && isThere ? { shop: place.name, collectBy: until } : null,
  };
}

const OPTIONAL = { leaves: "coming", reminder: "last_day", late: "late" } as const;
const optional = Object.keys(OPTIONAL) as OptionalMessage[];
const JUST_SAVED_MS = 5 * 60_000;

export function preferencesFrom(answer: ChosenAnswer): Preferences {
  const savedAt = moment(answer.saved_at);
  const isNews = savedAt !== null && Date.parse(answer.as_of) - savedAt < JUST_SAVED_MS;
  return {
    language: answer.language,
    wanted: optional.filter((one) => !answer.stopped.includes(OPTIONAL[one])),
    savedAt: isNews ? savedAt : null,
  };
}

export const stoppedBy = (wanted: readonly OptionalMessage[]) =>
  optional.filter((one) => !wanted.includes(one)).map((one) => OPTIONAL[one]);

type ServerKind = MyReportAnswer["kind"];
type ServerTrouble = NonNullable<MyReportAnswer["trouble"]>;

export const KIND_SENT: Readonly<Record<ReportKind, ServerKind>> = {
  NOT_RECEIVED: "not_received",
  WRONG_OR_EMPTY: "wrong_or_empty",
  DAMAGED: "damaged",
  NOT_ORDERED: "not_ordered",
  CANNOT_COLLECT: "cannot_collect",
  PAYMENT: "payment_query",
  OTHER: "other",
};
export const TROUBLE_SENT: Readonly<Record<PaymentTrouble, ServerTrouble>> = {
  SELLER_SAYS_NO: "seller_says_no",
  SELLER_IS_SILENT: "seller_is_silent",
  WRONG_TILL: "wrong_till",
  ASKED_FOR_MORE: "asked_for_more",
};
const KINDS: Readonly<Record<ServerKind, ReportKind>> = {
  not_received: "NOT_RECEIVED",
  wrong_or_empty: "WRONG_OR_EMPTY",
  damaged: "DAMAGED",
  not_ordered: "NOT_ORDERED",
  cannot_collect: "CANNOT_COLLECT",
  payment_query: "PAYMENT",
  other: "OTHER",
};
const TROUBLES: Readonly<Record<ServerTrouble, PaymentTrouble>> = {
  seller_says_no: "SELLER_SAYS_NO",
  seller_is_silent: "SELLER_IS_SILENT",
  wrong_till: "WRONG_TILL",
  asked_for_more: "ASKED_FOR_MORE",
};
const REPORT_STATUSES: Readonly<Record<MyReportAnswer["status"], ReportStatus>> = {
  open: "OPEN",
  in_progress: "IN_PROGRESS",
  waiting_on_customer: "WAITING_FOR_YOU",
  resolved: "ANSWERED",
  closed: "CLOSED",
};

/** A newer server may say a word that this page does not know yet. */
const wordFor = <Word extends string, Ours, Unknown>(
  words: Readonly<Record<Word, Ours>>,
  said: Word,
  unknown: Unknown,
): Ours | Unknown => (Object.hasOwn(words, said) ? words[said] : unknown);

export function reportingFrom(answer: ParcelAnswer, { report }: KnownReportAnswer): Reporting {
  const handedOver = answer.steps.find(({ kind }) => kind === "HANDED_OVER");
  const spot = handedOver?.spot ?? answer.place;
  return {
    seller: answer.seller,
    handedOver: handedOver
      ? { at: Date.parse(handedOver.at), place: spot ? `${spot.name}, ${spot.area}` : null }
      : null,
    open: report && {
      number: report.reference,
      at: Date.parse(report.at),
      status: wordFor(REPORT_STATUSES, report.status, "UNKNOWN"),
      readBy: moment(report.due_at),
      isSellerTold: report.seller_is_told ?? false,
    },
  };
}

export function myReportFrom(answer: ParcelAnswer, report: MyReportAnswer): MyReport {
  return {
    asOf: Date.parse(report.as_of),
    number: report.reference,
    parcelNumber: answer.number,
    seller: answer.seller,
    kind: wordFor(KINDS, report.kind, "OTHER"),
    trouble: report.trouble && wordFor(TROUBLES, report.trouble, null),
    status: wordFor(REPORT_STATUSES, report.status, "UNKNOWN"),
    readBy: moment(report.due_at),
    waitsUntil: moment(report.waits_until),
    hasObjected: report.has_objected,
    isSellerTold: report.seller_is_told,
    maySellerSee: report.seller_may_see,
    photosGoneAt: moment(report.photos_gone_at),
    closedAt: moment(report.closed_at),
    wasSilent: report.closed_because === "silent",
    entries: report.entries
      .map(({ kind, is_ours, words, at, photos }) => ({
        kind: kind satisfies EntryKind,
        isOurs: is_ours,
        at: Date.parse(at),
        words,
        photos,
      }))
      .reverse(),
  };
}
