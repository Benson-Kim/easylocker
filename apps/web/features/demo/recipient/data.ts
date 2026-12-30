import type { Money } from "../../../lib/format/values";
import type {
  PaymentClaim,
  Collection,
  DoorAddress,
  HistoryKind,
  HistoryStep,
  MissedVisit,
  MyReport,
  OtherPlace,
  Parcel,
  ReportEntry,
  Rider,
  RiderVisit,
  SellerPayment,
  Shop,
  ShopDay,
  ShopOption,
} from "../../recipient/port";

/** Names, numbers and places are invented. `at("12-31 14:05")` is in the last days of 2025. */
export function at(when: string): number {
  const year = when.startsWith("12") || when.startsWith("11") ? 2025 : 2026;
  return Date.parse(`${year}-${when.replace(" ", "T")}:00+03:00`);
}

export const NOW = at("12-31 14:06");
export const REFERENCE = "K7QM4XHD";
export const REPORT = "P3HX8RTC";
export const kes = (shillings: number): Money => ({ minor: shillings * 100, currency: "KES" });

const PHOTO =
  "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAFgAAABYAQMAAABLW6J3AAAABlBMVEXp7PJzfZPwRxQ7AAAAmElEQVR42t3QMQ6EIBAFUIgFpUfgKB4NjuZRPIIlheFLJvIdg2RN1m2W6jX8mfnG/NkbMNMjVtoj0QGZBnBnWxwZCYZqu+Llg8fi9WU/mdvbWd/Vu/3Sj+5N96l7/sVzPMWYCdvdnvou3Y8vTvwKfg7F+YypQVYcGVlDnXhhfB2g7cWp8STeGgdxbgycC3VsD8eHHg7PX3kHb1gqRQ3/yXoAAAAASUVORK5CYII=";

export const FIRST = "4821709344156";
export const SECOND = "4821709690215";
export const NJERI = "Njeri Fabrics";
export const KAMAU = "Kamau Phones";

const shop: Shop = {
  name: "Mama Njeri Shop",
  area: "Section 9, Thika",
  landmark: "Blue door, opposite the bus stage",
};

export const SHOP = shop.name;

const open = (opens: string, closes: string) => [{ opens, closes }];
const days: readonly ShopDay[] = [
  { date: "2025-12-31", hours: open("08:00", "19:00"), isHoliday: false },
  { date: "2026-01-01", hours: open("10:00", "16:00"), isHoliday: true },
  { date: "2026-01-02", hours: open("08:00", "19:00"), isHoliday: false },
  { date: "2026-01-03", hours: open("08:00", "18:00"), isHoliday: false },
];
export const holidayDays: readonly ShopDay[] = days.map((day) =>
  day.isHoliday ? { ...day, hours: [] } : day,
);

export const door: DoorAddress = {
  area: "Kapsoya, Eldoret",
  near: "Blue gate, near Kapsoya Primary",
};

const step = (
  kind: HistoryKind,
  when: string,
  town: string | null = null,
  place: string | null = null,
): HistoryStep => ({ kind, at: at(when), town, place, isBeingConfirmed: false });

export const been = {
  booked: step("BOOKED", "12-27 10:05"),
  collected: step("COLLECTED", "12-29 16:20", "Nairobi"),
  hub: step("AT_HUB", "12-29 18:50", "Nairobi"),
  left: step("LEFT_FOR", "12-31 06:30", "Nairobi", "Thika"),
  shop: step("AT_POINT", "12-31 09:10", "Thika", SHOP),
  handedOver: step("HANDED_OVER", "01-02 14:05", "Thika", SHOP),
  refused: step("REFUSED", "12-31 13:40"),
  denied: step("REFUSAL_DENIED", "12-31 13:50"),
  wasTrue: step("REFUSAL_TRUE", "12-31 14:00"),
  wanted: step("WANTED_AFTER_ALL", "12-31 14:01"),
  ended: step("TIME_ENDED", "01-02 18:00"),
  leftForSeller: step("LEFT_FOR_SELLER", "01-05 10:15", "Thika"),
  withSeller: step("BACK_WITH_SELLER", "01-06 12:40", "Nairobi"),
  care: step("IN_CUSTODY", "01-08 15:20", "Nairobi"),
  reported: step("REPORTED", "01-02 14:12", "Thika", SHOP),
  cancelled: step("CANCELLED", "12-28 12:10"),
  lost: step("LOST", "01-12 09:40"),
  damaged: step("DAMAGED", "01-05 09:40"),
  disposed: step("DISPOSED", "07-09 11:00", "Nairobi"),
  maybe: { ...step("AT_POINT", "12-31 13:50", "Thika", SHOP), isBeingConfirmed: true },
};
const toDoor = {
  booked: step("BOOKED", "12-30 09:20"),
  collected: step("COLLECTED", "12-30 15:40", "Nairobi"),
  hub: step("AT_HUB", "12-31 07:15", "Eldoret"),
  rider: step("WITH_RIDER", "12-31 13:05", "Eldoret"),
  tried: step("TRIED", "12-31 14:02", "Eldoret"),
};

export const LAST_DAY = at("01-02 18:00");
export const NEW_LAST_DAY = at("01-05 18:00");

export const parcel = (more: Partial<Parcel> = {}): Parcel => ({
  asOf: at("12-31 14:05"),
  number: FIRST,
  seller: NJERI,
  contents: "2 dresses",
  status: "AT_POINT",
  destination: { kind: "shop", shop, days },
  toPay: null,
  saidPaid: null,
  expectedOn: null,
  isLate: false,
  collectBy: LAST_DAY,
  acceptedAt: null,
  question: null,
  riderName: null,
  missed: null,
  shopSilentSince: null,
  isShopOut: false,
  isCodeLocked: false,
  refusal: null,
  hasReport: false,
  canOpen: { place: true, missed: true, rider: true },
  history: [been.shop, been.left, been.hub, been.collected, been.booked],
  ...more,
});

export const onWay = (more: Partial<Parcel> = {}) =>
  parcel({
    status: "IN_TRANSIT",
    collectBy: null,
    expectedOn: at("12-31 12:00"),
    history: [been.left, been.hub, been.collected, been.booked],
    ...more,
  });

export const doorParcel = (more: Partial<Parcel> = {}) =>
  parcel({
    number: SECOND,
    seller: KAMAU,
    contents: "1 phone cover",
    status: "IN_TRANSIT",
    destination: { kind: "door", address: door },
    collectBy: null,
    history: [toDoor.hub, toDoor.collected, toDoor.booked],
    ...more,
  });
export const withRider = [toDoor.rider, toDoor.hub, toDoor.collected];
export const tried = [toDoor.tried, toDoor.rider, toDoor.hub];

export const collection = (more: Partial<Collection> = {}): Collection => ({
  asOf: at("12-31 14:05"),
  number: FIRST,
  seller: NJERI,
  shop,
  days,
  collectBy: LAST_DAY,
  daysLeft: null,
  isLaterForClosing: false,
  toPay: null,
  saidPaid: null,
  isCodeLocked: false,
  mayLookInside: true,
  trouble: null,
  mayAskForTime: true,
  maySendSomeone: true,
  ...more,
});

const brian: Rider = {
  name: "Brian",
  photo: PHOTO,
  vehicle: "MOTORCYCLE",
  carrier: "Mwendo Carriers",
  lastArea: "Near Eldoret town",
  lastSeenAt: at("12-31 14:05"),
  phone: "0700 000 055",
};
export const RIDER_PHONE = brian.phone;
export const riderWith = (more: Partial<Rider>): Rider => ({ ...brian, ...more });

type Coming = Extract<RiderVisit, { kind: "coming" }>;
export const coming = (more: Partial<Coming> = {}): RiderVisit => ({
  kind: "coming",
  asOf: at("12-31 14:05"),
  number: SECOND,
  seller: KAMAU,
  rider: brian,
  address: door,
  toPay: null,
  riderBefore: null,
  spot: null,
  ...more,
});

type Choosing = Extract<MissedVisit, { kind: "choosing" }>;
export const NEXT_TRY = at("01-01 12:00");
export const missed = (more: Partial<Choosing> = {}): MissedVisit => ({
  kind: "choosing",
  reason: "NO_ANSWER",
  riderName: "Brian",
  seller: KAMAU,
  address: door,
  at: at("12-31 14:02"),
  until: null,
  waitedMinutes: 9,
  calls: 3,
  isCounted: true,
  tries: 1,
  triesLeft: 2,
  nextTryOn: NEXT_TRY,
  denied: null,
  ...more,
});

const option = (
  id: string,
  name: string,
  area: string,
  metres: number,
  closes: string,
  staffedBy: ShopOption["staffedBy"] = "SHOP",
): ShopOption => ({ id, name, area, metres, hours: open("08:00", closes), staffedBy });

export const shops = {
  chemist: option("sample-chemist", "Section 9 Chemist", "Section 9", 200, "20:00"),
  stationers: option("sample-stationers", "Makongeni Stationers", "Makongeni", 900, "18:30"),
  cargo: option(
    "sample-cargo",
    "Thika Stage Cargo Desk",
    "Thika Stage",
    2_000,
    "21:00",
    "BUS_COMPANY",
  ),
  kapsoya: option("sample-kapsoya", "Kapsoya Stationers", "Kapsoya", 400, "19:00"),
  eldoretCargo: option(
    "sample-eldoret",
    "Eldoret Stage Cargo Desk",
    "Eldoret Stage",
    3_000,
    "21:00",
    "BUS_COMPANY",
  ),
};

type AskingPlace = Extract<OtherPlace, { kind: "asking" }>;
export const askingPlace = (more: Partial<AskingPlace> = {}): OtherPlace => ({
  kind: "asking",
  reason: "SHOP_FULL",
  seller: NJERI,
  from: SHOP,
  hub: "Thika",
  toPay: null,
  askedOn: [at("12-31 13:00")],
  justFilledUp: null,
  options: [shops.chemist, shops.stationers, shops.cargo],
  ...more,
});

export const TILL = {
  kind: "till",
  number: "000000",
  endsIn: "00",
  name: "NJERI FABRICS",
} as const;
export const payment = (more: Partial<SellerPayment> = {}): SellerPayment => ({
  asOf: at("12-31 14:05"),
  seller: NJERI,
  at: "shop",
  amount: kes(1_500),
  when: "now",
  isNameWithheld: false,
  payTo: TILL,
  status: "EXPECTED",
  claim: null,
  answeredAt: null,
  maySayPaid: true,
  lastDay: LAST_DAY,
  moneyBack: null,
  ...more,
});
export const CLAIM = {
  at: at("12-31 14:20"),
  askedAt: at("12-31 14:20"),
  remindedAt: null,
  remindAt: at("12-31 14:25"),
  waitUntil: at("12-31 14:35"),
  supportAsksAt: at("01-01 14:20"),
  isWaitOver: false,
} satisfies PaymentClaim;

const entry = (
  kind: ReportEntry["kind"],
  when: string,
  words: string,
  photos = 0,
): ReportEntry => ({
  kind,
  isOurs: kind === "question" || kind === "answer",
  at: at(when),
  words,
  photos,
});

export const said = {
  first: entry("opened", "01-02 14:12", "I ordered 2 dresses. The bag had only 1.", 1),
  question: entry(
    "question",
    "01-03 09:15",
    "Please send a photo of the bag and its label. Is the bag torn?",
  ),
  answer: entry("added", "01-03 10:02", "The bag is not torn.", 1),
  result: entry(
    "answer",
    "01-05 11:28",
    "Njeri Fabrics packed only 1 dress. They will send the second one. You pay nothing for it.",
  ),
  objected: entry("objected", "01-05 11:40", ""),
  fine: entry("settled", "01-05 12:00", ""),
};

export const report = (more: Partial<MyReport> = {}): MyReport => ({
  asOf: at("01-02 15:45"),
  number: REPORT,
  parcelNumber: FIRST,
  seller: NJERI,
  kind: "WRONG_OR_EMPTY",
  trouble: null,
  status: "IN_PROGRESS",
  readBy: at("01-03 14:12"),
  waitsUntil: null,
  hasObjected: false,
  isSellerTold: true,
  maySellerSee: false,
  photosGoneAt: null,
  closedAt: null,
  wasSilent: false,
  entries: [said.first],
  ...more,
});
