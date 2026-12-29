import type { MyParcel } from "@easylocker/contracts";

import { moneyFromApi } from "../../lib/format/amount";
import {
  type CodeState,
  type Collection,
  type Destination,
  type HistoryStep,
  type MissedReason,
  type Parcel,
  type ParcelStatus,
  RecipientFailure,
  type ShopDay,
} from "./port";
import { noonOf } from "./words";

export type ParcelAnswer = MyParcel.SeeMyParcelMyParcelParcelGet.ResponseBody;
export type CodeAnswer = MyParcel.WhatBecameOfMyCodeMyParcelCodeGet.ResponseBody;
type Place = NonNullable<ParcelAnswer["place"]>;

const moment = (at: string | null | undefined) => (at ? Date.parse(at) : null);

const REASONS: Record<NonNullable<ParcelAnswer["missed"]>["reason"], MissedReason> = {
  NOT_ANSWERING: "NO_ANSWER",
  NOT_FOUND: "NOT_FOUND",
  REFUSED: "REFUSED",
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
    refusedAt: moment(answer.refused_at),
    hasReport: false,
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
    mayLookInside: answer.sealed_goods === null,
    trouble: troubleOf(place, wait.days_left, asOf),
    mayAskForTime: false,
    maySendSomeone: false,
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
