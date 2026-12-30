import type { Parcel, Preferences, RecipientPort, Reporting, Standing } from "../../recipient/port";
import { LARGEST_PHOTO_BYTES } from "../../recipient/photos";
import { RecipientFailure } from "../../recipient/port";
import type { PageId, Step, View } from "../../recipient/view";
import {
  askingPlace,
  at,
  been,
  CLAIM,
  collection,
  coming,
  door,
  doorParcel,
  FIRST,
  holidayDays,
  KAMAU,
  kes,
  LAST_DAY,
  missed,
  NEW_LAST_DAY,
  NEXT_TRY,
  NJERI,
  NOW,
  onWay,
  parcel,
  payment,
  TILL,
  REFERENCE,
  REPORT,
  report,
  RIDER_PHONE,
  riderWith,
  said,
  SHOP,
  shops,
  tried,
  withRider,
} from "./data";
import type { StatesOf } from "./states";

type Reads = {
  [
    Name in keyof RecipientPort as Parameters<RecipientPort[Name]> extends [] ? Name : never
  ]: Awaited<ReturnType<RecipientPort[Name]>>;
};
/** Where a press leads: a state of the page that the real pages would go to. */
export type Next = string | RecipientFailure;
type Writes = {
  [Name in keyof RecipientPort as Name extends keyof Reads ? never : Name]: (
    ...asked: Parameters<RecipientPort[Name]>
  ) => Next;
};

export interface Sample {
  now?: number;
  standing?: Standing;
  reads?: { [Name in keyof Reads]?: Reads[Name] | RecipientFailure };
  writes?: Partial<Writes>;
  /** What the digits lead to, when they are asked for. */
  match?: Awaited<ReturnType<RecipientPort["findParcel"]>>;
  step?: Step;
  /** Which state of another page belongs with this one. */
  leads?: Partial<Record<PageId, string>>;
  /** The page is shown as it is after this was typed and sent. */
  typed?: Readonly<Record<string, string>>;
  photo?: () => File;
  /** What became of a sending that got no answer. */
  fate?: "done" | "never";
  position?: NonNullable<View["position"]>;
  isOffline?: boolean;
  isLoading?: boolean;
}

const failed = () => new RecipientFailure("failed", REFERENCE);
const noAnswer = () => new RecipientFailure("noAnswer", REFERENCE);

const loading: Sample = { isLoading: true };
const away = (sample: Sample): Sample => ({ ...sample, isOffline: true });

const find: Record<StatesOf<"find">, Sample> = {
  ready: {},
  noMatch: {
    match: { kind: "noMatch", triesLeft: 4 },
    typed: { do: "find", number: "4821 7093 44156", digits: "0000" },
  },
  mistyped: { typed: { do: "find", number: "4821 7903 44156", digits: "0000" } },
  tooMany: {
    match: { kind: "locked", until: at("12-31 14:35") },
    typed: { do: "find", number: FIRST, digits: "0000" },
  },
  oldLink: { step: { step: "old-link" } },
  loading,
  error: {
    writes: { findParcel: failed },
    typed: { do: "find", number: FIRST, digits: "0000" },
  },
  offline: away({}),
  notAvailable: {
    writes: { findParcel: () => new RecipientFailure("notAvailable") },
    typed: { do: "find", number: FIRST, digits: "0000" },
  },
};

const link: Record<StatesOf<"link">, Sample> = {
  ready: {},
  loading,
  error: { writes: { openLink: failed }, typed: { do: "openIt" } },
  offline: away({}),
};

const booked = parcel({ status: "BOOKED", collectBy: null, history: [been.booked] });
const ended = parcel({ collectBy: LAST_DAY });
const later = (now: string, more: Parameters<typeof parcel>[0]): Sample => ({
  leads: { report: "delivered", myReport: "working" },
  now: at(now),
  reads: { parcel: { ...ended, asOf: at(now), ...more } },
});
const stranger = (progress: "moving" | "waiting" | "ended"): Sample => ({
  standing: "link",
  reads: { glimpse: { asOf: at("12-31 14:05"), progress } },
});

const refusal = (
  kind: NonNullable<Parcel["refusal"]>["kind"],
  objectUntil: number | null = null,
) => ({
  at: at("12-31 13:40"),
  kind,
  objectUntil,
  mayDeny: kind === "told" || kind === "doubt",
});

const UNNAMED = { seller: null, contents: null } as const;
const parcels: Record<StatesOf<"parcel">, Sample> = {
  atShop: { reads: { parcel: parcel() } },
  noNames: { reads: { parcel: parcel(UNNAMED) } },
  noNamesOnWay: { reads: { parcel: { ...booked, ...UNNAMED } } },
  booked: { reads: { parcel: booked }, writes: { acceptParcel: () => "right" } },
  right: { reads: { parcel: { ...booked, acceptedAt: NOW, asOf: NOW } } },
  packed: {
    reads: { parcel: { ...booked, status: "READY" } },
    writes: { acceptParcel: () => "right" },
  },
  onWay: {
    leads: { place: "asked" },
    now: at("12-31 08:21"),
    reads: { parcel: onWay({ asOf: at("12-31 08:20") }) },
  },
  atHub: {
    leads: { place: "asked" },
    now: at("12-29 19:12"),
    reads: {
      parcel: onWay({
        asOf: at("12-29 19:10"),
        status: "AT_HUB",
        history: [been.hub, been.collected, been.booked],
      }),
    },
  },
  late: {
    now: at("12-31 18:41"),
    reads: { parcel: onWay({ asOf: at("12-31 18:40"), isLate: true }) },
  },
  question: { reads: { parcel: onWay({ question: "SHOP_FULL" }) } },
  address: {
    reads: { parcel: doorParcel({ question: "ADDRESS" }) },
    writes: { confirmDoor: () => "confirmed" },
  },
  rider: {
    now: at("12-31 13:21"),
    reads: {
      parcel: doorParcel({
        asOf: at("12-31 13:20"),
        status: "OUT_FOR_DELIVERY",
        riderName: "Brian",
        history: withRider,
      }),
    },
  },
  missed: {
    now: at("12-31 14:21"),
    reads: {
      parcel: doorParcel({
        asOf: at("12-31 14:20"),
        missed: { at: at("12-31 14:02"), reason: "NO_ANSWER", hasCallRecord: true },
        history: tried,
      }),
    },
  },
  missedNoRecord: {
    now: at("12-31 14:21"),
    reads: {
      parcel: doorParcel({
        asOf: at("12-31 14:20"),
        missed: { at: at("12-31 14:02"), reason: "NO_ANSWER", hasCallRecord: false },
        history: tried,
      }),
    },
  },
  refused: {
    reads: {
      parcel: parcel({
        status: "EXPIRED",
        refusal: refusal("told", at("12-31 14:40")),
        history: [been.refused, been.shop, been.left],
      }),
    },
  },
  locked: { leads: { collect: "locked" }, reads: { parcel: parcel({ isCodeLocked: true }) } },
  refusedByMe: {
    reads: {
      parcel: parcel({
        status: "EXPIRED",
        refusal: refusal("yours"),
        history: [been.refused, been.shop, been.left],
      }),
    },
  },
  refusalChecked: {
    reads: {
      parcel: doorParcel({
        refusal: refusal("doubt"),
      }),
    },
  },
  refusalDenied: {
    reads: {
      parcel: parcel({
        status: "EXPIRED",
        refusal: refusal("denied"),
        history: [been.denied, been.refused, been.shop],
      }),
    },
  },
  refusalTrue: {
    reads: {
      parcel: parcel({
        status: "EXPIRED",
        refusal: refusal("upheld"),
        history: [been.wasTrue, been.denied, been.refused, been.shop],
      }),
    },
  },
  refusedReturning: later("01-05 11:30", {
    status: "RETURNING",
    history: [been.leftForSeller, been.refused, been.shop],
  }),
  wantedAfterAll: {
    reads: { parcel: parcel({ history: [been.wanted, been.denied, been.refused, been.shop] }) },
  },
  shopOut: { leads: { collect: "outOfUse" }, reads: { parcel: parcel({ isShopOut: true }) } },
  stands: {
    leads: { collect: "stands" },
    reads: { parcel: parcel({ collectBy: null, saidPaid: kes(1_500) }) },
  },
  maybe: {
    reads: {
      parcel: onWay({
        status: "UNKNOWN",
        expectedOn: null,
        history: [been.maybe, been.left, been.hub],
      }),
    },
  },
  atShopPay: { leads: { collect: "pay" }, reads: { parcel: parcel({ toPay: kes(1_500) }) } },
  lastDay: {
    leads: { collect: "lastDay" },
    now: at("01-02 09:01"),
    reads: { parcel: parcel({ asOf: at("01-02 09:00") }) },
  },
  delivered: later("01-02 14:20", {
    status: "DELIVERED",
    history: [been.handedOver, been.shop, been.left, been.hub],
  }),
  disputed: later("01-02 14:40", {
    status: "DISPUTED",
    hasReport: true,
    history: [been.reported, been.handedOver, been.shop],
  }),
  expired: later("01-03 08:10", {
    status: "EXPIRED",
    history: [been.ended, been.shop, been.left],
  }),
  returning: later("01-05 11:30", {
    status: "RETURNING",
    history: [been.leftForSeller, been.ended, been.shop],
  }),
  returned: later("01-06 13:00", {
    status: "RETURNED",
    history: [been.withSeller, been.leftForSeller, been.shop],
  }),
  held: later("01-09 09:00", {
    status: "IN_CUSTODY",
    history: [been.care, been.leftForSeller],
  }),
  cancelled: {
    reads: {
      parcel: parcel({
        status: "CANCELLED",
        collectBy: null,
        history: [been.cancelled, been.booked],
      }),
    },
  },
  lost: later("01-12 10:00", {
    status: "LOST",
    hasReport: true,
    history: [been.lost, been.hub, been.collected],
  }),
  damaged: later("01-05 10:00", {
    status: "DAMAGED",
    hasReport: true,
    history: [been.damaged, been.hub, been.collected],
  }),
  disposed: later("07-10 10:00", {
    status: "DISPOSED",
    history: [been.disposed, been.care],
  }),
  unknown: { reads: { parcel: doorParcel({ status: "UNKNOWN" }) } },
  old: {
    reads: {
      parcel: parcel({
        asOf: at("12-31 09:10"),
        shopSilentSince: at("12-31 09:10"),
        history: [been.shop, been.left],
      }),
    },
  },
  otherMoving: stranger("moving"),
  otherWaiting: stranger("waiting"),
  otherWrong: {
    ...stranger("moving"),
    match: { kind: "noMatch", triesLeft: 4 },
    typed: { do: "show", digits: "0000" },
  },
  otherEnded: stranger("ended"),
  loading,
  error: { reads: { parcel: failed() } },
  offline: away({ reads: { parcel: parcel() } }),
};

const collect: Record<StatesOf<"collect">, Sample> = {
  ready: { reads: { collection: collection() } },
  closed: { now: at("12-31 19:40"), reads: { collection: collection() } },
  holiday: {
    now: at("01-01 11:00"),
    reads: {
      collection: collection({
        days: holidayDays,
        collectBy: at("01-03 18:00"),
        isLaterForClosing: true,
      }),
    },
  },
  noNetwork: {
    reads: {
      collection: collection({ trouble: { kind: "noNetwork", heardAt: at("12-31 11:20") } }),
    },
  },
  outOfUse: {
    reads: {
      collection: collection({
        trouble: { kind: "outOfUse", since: at("12-31 12:30"), daysLeft: 2 },
      }),
    },
  },
  locked: {
    leads: { parcel: "locked" },
    reads: { collection: collection({ isCodeLocked: true }) },
  },
  stands: {
    leads: { parcel: "stands" },
    reads: {
      collection: collection({ collectBy: null, daysLeft: 2, saidPaid: kes(1_500) }),
    },
  },
  lastDay: { now: at("01-02 09:01"), reads: { collection: collection() } },
  pay: {
    leads: { parcel: "atShopPay" },
    reads: { collection: collection({ toPay: kes(1_500), mayLookInside: false }) },
  },
  look: {
    leads: { parcel: "atShopPay" },
    reads: { collection: collection({ toPay: kes(1_500), mayLookInside: true }) },
  },
  loading,
  error: { reads: { collection: failed() } },
  offline: away({ reads: { collection: collection() } }),
};

const sent = { kind: "sent", at: NOW, isNew: false, isForShop: true, arrival: "notSaid" } as const;
const code: Record<StatesOf<"code">, Sample> = {
  ready: { reads: { code: { kind: "ready" } }, writes: { sendCode: () => "sent" } },
  sent: { reads: { code: sent } },
  notCome: {
    reads: { code: sent },
    step: { step: "not-come" },
    writes: { sendCode: () => "tooOften" },
  },
  arrived: { reads: { code: { ...sent, arrival: "arrived" } }, step: { step: "not-come" } },
  failed: {
    reads: { code: { ...sent, arrival: "failed" } },
    writes: { sendCode: () => "sent" },
  },
  tooOften: {
    reads: { code: { kind: "tooOften", times: 3, per: "hour", againAt: at("12-31 15:10") } },
  },
  locked: { reads: { code: { kind: "locked" } } },
  notYet: { reads: { code: { kind: "notYet" } } },
  newCode: { reads: { code: { ...sent, isNew: true } } },
  cannotSend: {
    reads: { code: { kind: "cannotSend", reference: REFERENCE, at: NOW } },
    writes: { sendCode: () => "sent" },
  },
  loading,
  offline: away({ reads: { code: { kind: "ready" } } }),
};

const refusable = {
  kind: "open",
  at: "seller",
  number: FIRST,
  seller: NJERI,
  contents: "2 dresses",
} as const;
const refuse: Record<StatesOf<"refuse">, Sample> = {
  ready: {
    standing: "holder",
    reads: { refusal: refusable },
    writes: { refuseParcel: () => "done" },
  },
  noNames: { reads: { refusal: { ...refusable, ...UNNAMED } } },
  atShop: {
    standing: "holder",
    reads: { refusal: { ...refusable, at: "shop" } },
    writes: { refuseParcel: () => "doneAtShop" },
  },
  proof: {
    reads: { refusal: refusable },
    writes: { askForProof: () => "proof" },
    typed: { do: "notOrdered" },
  },
  proofWrong: {
    reads: { refusal: refusable },
    writes: { askForProof: () => "proof" },
    match: { kind: "noMatch", triesLeft: 4 },
    typed: { do: "typeProof", pressed: "notOrdered", pressedKey: "k", code: "000000" },
  },
  done: {
    reads: {
      refusal: {
        kind: "refused",
        number: FIRST,
        seller: NJERI,
        at: at("12-31 14:07"),
        isSent: false,
      },
    },
  },
  doneAtShop: {
    reads: {
      refusal: {
        kind: "refused",
        number: FIRST,
        seller: NJERI,
        at: at("12-31 14:07"),
        isSent: true,
      },
    },
  },
  tooLate: { reads: { refusal: { kind: "tooLate", seller: NJERI } } },
  already: { reads: { refusal: { kind: "alreadyCancelled", at: at("12-28 12:10") } } },
  unknown: {
    reads: { refusal: { kind: "unknown", sentAt: at("12-31 14:07"), reference: REFERENCE } },
  },
  loading,
  offline: away({ reads: { refusal: refusable } }),
};

const wanted: Preferences = {
  language: "en",
  wanted: ["leaves", "reminder", "late"],
  savedAt: null,
};
const messages: Record<StatesOf<"messages">, Sample> = {
  ready: { reads: { preferences: wanted }, writes: { savePreferences: () => "saved" } },
  saved: {
    now: at("12-31 14:08"),
    reads: { preferences: { ...wanted, savedAt: at("12-31 14:08") } },
    writes: { savePreferences: () => "saved" },
  },
  loading,
  error: {
    reads: { preferences: wanted },
    writes: { savePreferences: failed },
    typed: { do: "save", language: "en", wanted: "leaves" },
  },
  offline: away({ reads: { preferences: wanted } }),
};

const sentMessages = {
  number: FIRST,
  seller: NJERI,
  sent: [
    { at: at("12-31 09:12"), kind: "CAN_COLLECT" },
    { at: at("12-29 16:25"), kind: "LEFT_SELLER" },
    { at: at("12-27 10:06"), kind: "BOOKED" },
  ],
  waitingAt: { shop: SHOP, collectBy: LAST_DAY },
} as const;
const realSms: Record<StatesOf<"realSms">, Sample> = {
  ready: { reads: { sentMessages } },
  general: { standing: "nobody", reads: { sentMessages: null } },
  notListed: { reads: { sentMessages }, step: { step: "not-listed" } },
  empty: { reads: { sentMessages: { ...sentMessages, sent: [], waitingAt: null } } },
  loading,
  error: { reads: { sentMessages: failed() } },
  offline: away({ reads: { sentMessages } }),
};

const doorAsking = {
  kind: "asking",
  seller: KAMAU,
  address: door,
  hasPin: false,
  lastTime: null,
} as const;
const correcting: Sample = {
  reads: { doorPlace: doorAsking },
  writes: { correctDoor: () => "confirmed" },
  step: { step: "correct" },
};
const doors: Record<StatesOf<"door">, Sample> = {
  ready: {
    leads: { place: "fromDoor" },
    reads: { doorPlace: doorAsking },
    writes: { confirmDoor: () => "confirmed" },
  },
  lastTime: {
    reads: { doorPlace: { ...doorAsking, lastTime: { at: at("11-12 12:00") } } },
    writes: { confirmDoor: () => "confirmed" },
  },
  correct: correcting,
  noPosition: { ...correcting, position: { kind: "refused" } },
  widePosition: { ...correcting, position: { kind: "wide", metres: 400 } },
  missing: { ...correcting, typed: { do: "correct", area: door.area, near: "" } },
  confirmed: { reads: { doorPlace: { kind: "confirmed", address: door } } },
  riderLeft: {
    reads: {
      doorPlace: {
        kind: "riderLeft",
        address: door,
        riderName: "Brian",
        riderPhone: RIDER_PHONE,
      },
    },
  },
  sellerPin: {
    reads: { doorPlace: { ...doorAsking, hasPin: true } },
    writes: { confirmDoor: () => "confirmed" },
  },
  loading,
  error: {
    ...correcting,
    writes: { correctDoor: failed },
    typed: { do: "correct", ...door },
  },
  offline: away({
    ...correcting,
    typed: { area: door.area, near: "Green gate, behind Kapsoya Primary" },
  }),
};

const rider: Record<StatesOf<"rider">, Sample> = {
  ready: { reads: { riderVisit: coming() } },
  noPhoto: { reads: { riderVisit: coming({ rider: riderWith({ photo: null }) }) } },
  changed: {
    now: at("12-31 14:21"),
    reads: {
      riderVisit: coming({
        rider: riderWith({
          name: "Peter",
          photo: null,
          lastArea: "Kapsoya",
          lastSeenAt: at("12-31 14:20"),
        }),
        riderBefore: "Brian",
      }),
    },
  },
  spot: {
    reads: { riderVisit: coming() },
    step: { step: "spot" },
    writes: { proposeSpot: () => "spotSent" },
  },
  spotSent: {
    now: at("12-31 14:07"),
    reads: {
      riderVisit: coming({
        spot: { words: "Kapsoya Primary, main gate", sentAt: at("12-31 14:07"), isSeen: false },
      }),
    },
  },
  spotSeen: {
    now: at("12-31 14:09"),
    reads: {
      riderVisit: coming({
        spot: { words: "Kapsoya Primary, main gate", sentAt: at("12-31 14:07"), isSeen: true },
      }),
    },
  },
  payDoor: { leads: { payment: "atDoor" }, reads: { riderVisit: coming({ toPay: kes(1_500) }) } },
  notComing: {
    now: at("12-31 16:45"),
    reads: {
      riderVisit: {
        kind: "notComing",
        riderName: "Brian",
        hub: "Eldoret",
        at: at("12-31 16:40"),
      },
    },
  },
  loading,
  error: { reads: { riderVisit: failed() } },
  offline: away({ reads: { riderVisit: coming() } }),
};

const choices: Sample["writes"] = {
  answerMissed: (answer) =>
    ({
      tryAgain: "again",
      wantIt: "again",
      riderDidNotCome: "denied",
      didNotRefuse: "didNotRefuse",
      refused: "goesBack",
    })[answer],
};
const missedSample = (more?: Parameters<typeof missed>[0]): Sample => ({
  leads: { place: "fromDoor" },
  now: at("12-31 14:21"),
  reads: { missedVisit: missed(more) },
  writes: choices,
});
const missedVisits: Record<StatesOf<"missed">, Sample> = {
  ready: missedSample(),
  noRecord: missedSample({ calls: null, waitedMinutes: null, isCounted: false, triesLeft: 3 }),
  denied: {
    ...missedSample({ denied: { at: at("12-31 15:10"), report: REPORT }, triesLeft: 3 }),
    now: at("12-31 15:10"),
  },
  notFound: missedSample({
    reason: "NOT_FOUND",
    at: at("12-31 13:55"),
    until: at("12-31 14:10"),
  }),
  refused: missedSample({ reason: "REFUSED" }),
  didNotRefuse: {
    reads: { missedVisit: { kind: "again", on: NEXT_TRY, address: door, report: REPORT } },
  },
  goesBack: {
    now: at("12-31 15:12"),
    reads: {
      missedVisit: {
        kind: "goesBack",
        seller: KAMAU,
        town: "Eldoret",
        saidAt: at("12-31 15:12"),
      },
    },
  },
  notSafe: missedSample({ reason: "NOT_SAFE", isCounted: false, triesLeft: 3 }),
  placeClosed: missedSample({ reason: "PLACE_CLOSED" }),
  again: {
    reads: { missedVisit: { kind: "again", on: NEXT_TRY, address: door, report: null } },
  },
  lastTry: missedSample({ tries: 2, triesLeft: 1 }),
  noneLeft: {
    reads: { missedVisit: { kind: "noneLeft", seller: KAMAU, town: "Eldoret", tries: 3 } },
  },
  loading,
  error: {
    ...missedSample(),
    writes: { answerMissed: failed },
    typed: { do: "tryAgain" },
  },
  offline: away(missedSample()),
};

const placeWrites: Sample["writes"] = {
  answerPlace: (answer) => {
    if (answer === "keep") return "kept";
    if (answer === "sendBack") return "returning";
    return { "sample-chemist": "done", "sample-kapsoya": "doorDone" }[answer.shop] ?? "otherDone";
  },
};
const asking = (more?: Parameters<typeof askingPlace>[0], step?: Step): Sample => ({
  reads: { otherPlace: askingPlace(more) },
  writes: placeWrites,
  ...(step ? { step } : {}),
});
const moving = (to: (typeof shops)["chemist"], saidAt: string, isFromDoor = false): Sample => ({
  now: at(saidAt),
  reads: {
    otherPlace: {
      kind: "moving",
      to,
      from: isFromDoor ? "the blue gate" : SHOP,
      town: isFromDoor ? "Eldoret" : "Thika",
      saidAt: at(saidAt),
      isFromDoor,
    },
  },
});
const place: Record<StatesOf<"place">, Sample> = {
  ready: asking(),
  other: asking({}, { shop: shops.stationers.id }),
  closed: asking({ reason: "SHOP_CLOSED" }),
  asked: asking({ reason: "PERSON_ASKED" }),
  fromDoor: asking({
    reason: "FROM_DOOR",
    seller: KAMAU,
    from: door.near,
    options: [shops.kapsoya, shops.eldoretCargo],
  }),
  done: moving(shops.chemist, "12-31 14:09"),
  otherDone: moving(shops.stationers, "12-31 14:10"),
  doorDone: moving(shops.kapsoya, "12-31 15:12", true),
  kept: {
    reads: {
      otherPlace: { kind: "kept", hub: "Thika", shop: SHOP, askAgainOn: at("01-07 12:00") },
    },
  },
  filledUp: asking({
    justFilledUp: shops.chemist.name,
    options: [shops.stationers, shops.cargo],
  }),
  arrived: { reads: { otherPlace: { kind: "arrived", shop: SHOP } } },
  pay: asking({ toPay: kes(1_500), options: [shops.chemist, shops.stationers] }),
  waiting: asking({ askedOn: [at("12-29 12:00"), at("12-31 09:00")] }),
  noPlace: {
    reads: { otherPlace: { kind: "noPlace", hub: "Thika" } },
    writes: placeWrites,
  },
  loading,
  error: {
    ...asking(),
    writes: { answerPlace: failed },
    typed: { do: "yes", shop: shops.chemist.id },
  },
  offline: away(asking()),
};

const offer = {
  kind: "offer",
  shop: SHOP,
  lastDay: LAST_DAY,
  newLastDay: NEW_LAST_DAY,
  timesLeft: 2,
  wasGiven: false,
  seen: new Date(LAST_DAY).toISOString(),
} as const;
const after = { shop: SHOP, lastDay: LAST_DAY, wasGiven: false } as const;
const most = { kind: "mostGiven", seller: NJERI, shop: SHOP, lastDay: NEW_LAST_DAY } as const;
const time: Record<StatesOf<"time">, Sample> = {
  ready: { reads: { moreTime: offer }, writes: { askForTime: () => "given" } },
  given: {
    step: { step: "given" },
    reads: { moreTime: { ...offer, lastDay: NEW_LAST_DAY, timesLeft: 1, wasGiven: true } },
  },
  noSpace: { reads: { moreTime: { kind: "noSpace", ...after } } },
  closing: { reads: { moreTime: { kind: "closing", ...after } } },
  most: { reads: { moreTime: { ...most, wasGiven: true } } },
  notThere: { reads: { moreTime: { kind: "notThere" } } },
  goesBack: { reads: { moreTime: { kind: "goesBack", seller: NJERI } } },
  refused: { reads: { moreTime: { kind: "refused", shop: SHOP } } },
  inDoubt: { reads: { moreTime: { kind: "inDoubt" } } },
  passed: {
    now: at("01-03 08:10"),
    reads: { moreTime: { kind: "passed", shop: SHOP, endedAt: LAST_DAY } },
  },
  paused: {
    leads: { collect: "outOfUse" },
    reads: { moreTime: { kind: "paused", shop: SHOP, daysLeft: 2 } },
  },
  check: { standing: "reader", reads: { moreTime: offer } },
  noAnswer: {
    reads: { moreTime: offer },
    writes: { askForTime: noAnswer },
    typed: { do: "ask" },
  },
  loading,
  error: { reads: { moreTime: offer }, writes: { askForTime: failed }, typed: { do: "ask" } },
  offline: away({ reads: { moreTime: offer } }),
};

const nobody = { kind: "nobody", number: FIRST, removed: null } as const;
const OTIENO = "Otieno Odhiambo";
const allowed = {
  kind: "allowed",
  number: FIRST,
  name: OTIENO,
  shop: SHOP,
  until: LAST_DAY,
} as const;
const naming: Sample = {
  reads: { someoneElse: nobody },
  writes: { allowSomeone: () => "allowed" },
};
const someone: Record<StatesOf<"someone">, Sample> = {
  ready: naming,
  shortName: { ...naming, typed: { do: "allow", name: "Otieno" } },
  allowed: { reads: { someoneElse: allowed } },
  changeName: { ...naming, reads: { someoneElse: allowed }, step: { step: "name" } },
  removeAsk: {
    reads: { someoneElse: allowed },
    step: { step: "remove" },
    writes: { removeSomeone: () => "removed" },
  },
  removed: {
    now: at("12-31 14:15"),
    reads: {
      someoneElse: { ...nobody, removed: { at: at("12-31 14:15"), isCodeNew: true } },
    },
  },
  loading,
  error: { ...naming, writes: { allowSomeone: failed }, typed: { do: "allow", name: OTIENO } },
  offline: away({ ...naming, typed: { name: OTIENO } }),
};

const paid = (now: string, more: Parameters<typeof payment>[0]): Sample => ({
  now: at(now),
  reads: {
    sellerPayment: payment({ asOf: at(now), payTo: null, maySayPaid: false, ...more }),
  },
});
const paying = (more: Parameters<typeof payment>[0] = {}): Sample => ({
  reads: { sellerPayment: payment(more) },
  writes: { sayPaid: () => "asking" },
});
const kamau = { at: "door", seller: KAMAU, lastDay: null } as const;
const payments: Record<StatesOf<"payment">, Sample> = {
  ready: paying(),
  noName: paying({ payTo: { ...TILL, name: null } }),
  pochi: paying({ payTo: { kind: "pochi", number: null, endsIn: "00", name: "NJERI FABRICS" } }),
  nowhere: paying({ payTo: null }),
  noNames: paying({ seller: null, payTo: null, isNameWithheld: true }),
  atDoor: paying({ ...kamau, payTo: { ...TILL, name: "KAMAU PHONES" } }),
  later: paying({ when: "notYet", payTo: null, maySayPaid: false, lastDay: null }),
  asking: paid("12-31 14:20", { status: "CLAIMED_PAID", claim: { ...CLAIM, askedAt: null } }),
  waiting: paid("12-31 14:22", { status: "CLAIMED_PAID", claim: CLAIM }),
  silent: paid("12-31 14:36", { status: "CLAIMED_PAID", claim: CLAIM }),
  waitOver: paid("01-08 15:00", {
    status: "CLAIMED_PAID",
    claim: { ...CLAIM, isWaitOver: true },
    lastDay: at("01-10 18:00"),
  }),
  confirmed: paid("12-31 14:27", { status: "CONFIRMED", answeredAt: at("12-31 14:27") }),
  notArrived: {
    ...paid("12-31 14:31", {
      status: "DISPUTED",
      answeredAt: at("12-31 14:31"),
      payTo: TILL,
      maySayPaid: true,
    }),
    writes: { sayPaid: () => "asking" },
  },
  saidEnough: paid("12-31 14:31", {
    status: "DISPUTED",
    answeredAt: at("12-31 14:31"),
    payTo: TILL,
  }),
  waived: paid("12-31 14:05", { status: "WAIVED", answeredAt: at("12-31 13:10") }),
  moneyBack: paid("01-08 15:00", {
    status: "CONFIRMED",
    when: "over",
    moneyBack: { saidRepaidAt: null, isSettled: false },
  }),
  saidRepaid: paid("01-08 15:00", {
    status: "CONFIRMED",
    when: "over",
    moneyBack: { saidRepaidAt: at("01-08 14:10"), isSettled: false },
  }),
  settled: paid("01-08 15:00", {
    status: "CONFIRMED",
    when: "over",
    moneyBack: { saidRepaidAt: at("01-06 14:10"), isSettled: true },
  }),
  loading,
  error: { reads: { sellerPayment: failed() } },
  offline: away({ reads: { sellerPayment: payment() } }),
};

const nothingYet: Reporting = { seller: NJERI, handedOver: null, open: null };
const handedOver: Reporting = {
  ...nothingYet,
  handedOver: { at: at("01-02 14:05"), place: `${SHOP}, Thika` },
};
const reported = {
  number: REPORT,
  at: at("01-02 14:12"),
  status: "OPEN",
  readBy: at("01-03 14:12"),
  isSellerTold: true,
} as const;
const reporting = (data: Reporting, more: Sample = {}): Sample => ({
  now: at("01-02 14:12"),
  reads: { reporting: data },
  writes: { sendReport: () => "sent" },
  ...more,
});
const justSent: Reporting = {
  ...handedOver,
  open: reported,
};
const WHAT_HAPPENED = said.first.words;
const telling = { do: "send", kind: "WRONG_OR_EMPTY", words: WHAT_HAPPENED };
const bagPhoto = () => new File(["bag"], "bag.jpg", { type: "image/jpeg" });
const reports: Record<StatesOf<"report">, Sample> = {
  ready: reporting(nothingYet, { now: NOW }),
  delivered: reporting(handedOver),
  nothingChosen: reporting(handedOver, { typed: { do: "choose" } }),
  notMe: reporting(handedOver, { step: { step: "not-me" } }),
  tell: reporting(handedOver, { step: { about: "WRONG_OR_EMPTY" } }),
  photoLarge: reporting(handedOver, {
    typed: telling,
    photo: () =>
      new File([new Uint8Array(LARGEST_PHOTO_BYTES + 1)], "bag.jpg", { type: "image/jpeg" }),
  }),
  payment: reporting(nothingYet, { now: NOW, step: { about: "PAYMENT" } }),
  sent: reporting(justSent, { step: { step: "sent" } }),
  open: reporting({
    ...justSent,
    open: { ...reported, status: "IN_PROGRESS" },
  }),
  otherPhone: reporting({
    ...justSent,
    open: { ...reported, number: null, isSellerTold: false },
  }),
  loading,
  error: reporting(handedOver, { typed: telling, writes: { sendReport: failed } }),
  photosFailed: reporting(handedOver, {
    typed: telling,
    photo: bagPhoto,
    writes: { sendReport: failed },
  }),
  noAnswer: reporting(handedOver, {
    typed: telling,
    photo: bagPhoto,
    fate: "never",
    writes: { sendReport: () => new RecipientFailure("noAnswer", REFERENCE) },
  }),
  offline: away(
    reporting(handedOver, {
      step: { about: "WRONG_OR_EMPTY" },
      typed: { words: WHAT_HAPPENED },
    }),
  ),
};

const mine = (now: string, more: Parameters<typeof report>[0]): Sample => ({
  now: at(now),
  reads: { myReport: report({ asOf: at(now), ...more }) },
  writes: {
    addToReport: () => "noteSent",
    answerReport: (isSettled) => (isSettled ? "closed" : "objected"),
    letSellerSee: (maySee) => (maySee ? "objected" : "working"),
  },
});
const talk = [said.question, said.first];
const myReports: Record<StatesOf<"myReport">, Sample> = {
  ready: mine("01-03 09:20", {
    status: "WAITING_FOR_YOU",
    readBy: null,
    waitsUntil: at("01-10 09:15"),
    entries: talk,
  }),
  open: mine("01-02 14:15", { status: "OPEN" }),
  working: mine("01-02 15:45", {}),
  tooLate: mine("01-03 16:00", { status: "OPEN" }),
  noteSent: {
    ...mine("01-03 10:02", {
      status: "OPEN",
      readBy: at("01-04 10:02"),
      entries: [said.answer, ...talk],
    }),
    step: { step: "added" },
  },
  answered: mine("01-05 11:30", {
    status: "ANSWERED",
    readBy: null,
    waitsUntil: at("01-12 11:28"),
    entries: [said.result, said.answer, ...talk],
  }),
  objected: mine("01-05 11:41", {
    status: "OPEN",
    readBy: at("01-08 11:40"),
    hasObjected: true,
    maySellerSee: true,
    entries: [said.objected, said.result, said.answer, ...talk],
  }),
  closed: mine("01-05 12:00", {
    status: "CLOSED",
    readBy: null,
    closedAt: at("01-05 12:00"),
    entries: [said.fine, said.result, said.answer, ...talk],
  }),
  needsPhone: { now: at("01-05 12:00"), reads: { myReport: null } },
  unknown: mine("01-02 15:45", { status: "UNKNOWN", readBy: null }),
  loading,
  error: { reads: { myReport: failed() } },
  offline: away(mine("01-02 15:45", {})),
};

export const samples: Readonly<Record<PageId, Readonly<Record<string, Sample>>>> = {
  find,
  link,
  parcel: parcels,
  collect,
  code,
  refuse,
  messages,
  realSms,
  door: doors,
  rider,
  missed: missedVisits,
  place,
  time,
  someone,
  payment: payments,
  report: reports,
  myReport: myReports,
};
