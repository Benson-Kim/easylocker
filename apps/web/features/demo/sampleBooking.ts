import type { ParcelSize } from "@easylocker/rules";

import { type BookingForm, emptyForm } from "../booking/model";
import { deviceDrafts } from "../booking/draftStorage";
import type { Draft, DraftOwner, DraftStore } from "../booking/drafts";
import type { BookingPort, Place, Quote, SavedRecipient } from "../booking/port";
import { never, noAnswer, refusal } from "./outcomes";
import { DEMO_NOW, demoClock } from "./sampleData";
import { kes } from "./sampleParcels";

export const demoOwner: DraftOwner = { personId: "sample", organisationId: "njeri-fabrics" };

function memoryStorage(): Storage {
  const kept = new Map<string, string>();
  return {
    get length() {
      return kept.size;
    },
    clear: () => kept.clear(),
    getItem: (key) => kept.get(key) ?? null,
    key: (index) => [...kept.keys()][index] ?? null,
    removeItem: (key) => void kept.delete(key),
    setItem: (key, value) => void kept.set(key, value),
  };
}

/** Drafts that are gone when the page is. Nothing of the demo stays on the device. */
export function demoDrafts(drafts: readonly Draft[]): DraftStore {
  const storage = memoryStorage();
  const store = deviceDrafts(() => storage, new EventTarget(), demoClock);
  drafts.forEach((draft) => store.save(demoOwner, draft));
  return store;
}

export const sampleForm: BookingForm = {
  ...emptyForm,
  name: "Achieng Odhiambo",
  phone: "0700 000 412",
  phoneAgain: "0700 000 412",
  sizePreset: "medium",
  weightBand: 5,
  contents: "2 cotton dresses",
  declaredValue: "2400",
  refusedGoods: { listVersion: 1, contains: [] },
  acceptsRule: true,
  fromArea: "Nairobi CBD",
  kind: "DOOR",
  toArea: "Eldoret",
  address: "Kapsoya Estate, House 14",
  landmark: "Blue gate after the church",
  service: "NEXT_DAY",
  payOnDelivery: "2400",
};

export function sampleDraft(more: Partial<Draft> = {}): Draft {
  return {
    id: "sample-draft",
    key: "sample-key",
    addressIntent: null,
    address: null,
    form: sampleForm,
    savedAt: DEMO_NOW - 4 * 60_000,
    attempt: null,
    refusal: null,
    ...more,
  };
}

export const sampleAttempt = (confirmedAt: number): NonNullable<Draft["attempt"]> => ({
  request: {
    quote: { quoteId: "quote", optionId: "NEXT_DAY" },
    destination: { kind: "DOOR", id: "address" },
    recipient: {
      name: sampleForm.name,
      phone: sampleForm.phone,
      phoneAgain: sampleForm.phoneAgain,
      email: null,
    },
    size: { lengthMm: 550, widthMm: 350, heightMm: 160, weightG: 5_000 },
    contents: sampleForm.contents,
    isDiscreet: false,
    declaredValue: "2400",
    refusedGoods: { listVersion: 1, contains: [] },
    dropOffId: null,
    acceptsRule: true,
    payOnDelivery: "2400",
  },
  confirmedAt,
});

const roomy: ParcelSize = { lengthMm: 580, widthMm: 360, heightMm: 360, weightG: 15_000 };
const tight: ParcelSize = { lengthMm: 580, widthMm: 360, heightMm: 65, weightG: 15_000 };
const week = (opens: string, closes: string) =>
  Array.from({ length: 7 }, (_, weekday) => ({ weekday, opens, closes }));

const places: readonly Place[] = [
  {
    id: "mega-plaza",
    name: "Kisumu Mega Plaza",
    area: "Kisumu",
    address: "Oginga Odinga Street",
    landmark: null,
    isOpenNow: true,
    hours: week("06:00", "22:00"),
    limit: roomy,
  },
  {
    id: "west-end",
    name: "Kisumu West End",
    area: "Kisumu",
    address: "Jomo Kenyatta Highway",
    landmark: null,
    isOpenNow: false,
    hours: week("08:00", "21:00"),
    limit: tight,
  },
];

export const sampleQuote: Quote = {
  asOf: DEMO_NOW,
  options: [
    {
      quote: { quoteId: "quote", optionId: "NEXT_DAY" },
      service: "NEXT_DAY",
      total: kes(380),
      lines: [
        { kind: "collect", amount: kes(80) },
        { kind: "line_haul", amount: kes(250) },
        { kind: "door", amount: kes(50) },
      ],
      expiresAt: DEMO_NOW + 30 * 60_000,
    },
    {
      quote: { quoteId: "quote", optionId: "STANDARD" },
      service: "STANDARD",
      total: kes(250),
      lines: [
        { kind: "collect", amount: kes(80) },
        { kind: "line_haul", amount: kes(120) },
        { kind: "door", amount: kes(50) },
      ],
      expiresAt: DEMO_NOW + 30 * 60_000,
    },
  ],
  missing: [{ service: "SAME_DAY", reason: "no_rate" }],
};

const saved: readonly SavedRecipient[] = [
  { id: "r1", version: 1, name: "Achieng Odhiambo", phone: "+254700000412", email: null },
  { id: "r2", version: 1, name: "Brian Mutua", phone: "+254700000433", email: null },
];

export type BookOutcome = "booked" | "noAnswer" | "sending" | "priceChanged" | "mustPrepay";

interface SampleSeller {
  isPriced?: boolean;
  hasTill?: boolean;
}

export function sampleBookingPort(
  outcome: BookOutcome,
  { isPriced = true, hasTill = true }: SampleSeller = {},
): BookingPort {
  const page = <Item>(items: readonly Item[]) =>
    Promise.resolve({ asOf: DEMO_NOW, items, nextCursor: null });
  let tries = 0;
  return {
    areas: () => Promise.resolve(["Nairobi CBD", "Westlands", "Eldoret", "Kisumu", "Nakuru"]),
    refusedGoods: () =>
      Promise.resolve({
        version: 1,
        categories: ["CASH", "MEDICINES", "ALCOHOL", "TOBACCO", "PERISHABLES"],
      }),
    takesPayOnDelivery: () => Promise.resolve(hasTill),
    collectionAddress: () =>
      Promise.resolve({ version: 1, area: "Nairobi CBD", text: "River Road", landmark: null }),
    setCollectionAddress: () => Promise.resolve(undefined),
    quote: () =>
      isPriced ? Promise.resolve(sampleQuote) : Promise.reject(refusal(503, "unavailable")),
    places: () => page(places),
    recipients: () => page(saved),
    saveRecipient: ({ name, phone, email }) =>
      Promise.resolve({ id: "r3", version: 1, name, phone, email }),
    changeRecipient: () => Promise.resolve(saved[0] as SavedRecipient),
    enterAddress: () => Promise.resolve("address"),
    book: () => {
      tries += 1;
      if (outcome === "sending") return never;
      if (outcome === "noAnswer") return Promise.reject(noAnswer());
      if (outcome === "mustPrepay") return Promise.reject(refusal(409, "recipient_must_prepay"));
      if (outcome === "priceChanged" && tries === 1) {
        const details = {
          quote_id: "quote-2",
          option_id: "NEXT_DAY",
          before: { amount: "380.00", currency: "KES" },
          after: { amount: "410.00", currency: "KES" },
        };
        return Promise.reject(refusal(409, "price_changed", { details }));
      }
      return Promise.resolve({
        parcelId: "sample-6",
        trackingNumber: "4822331800122",
        status: "BOOKED",
        total: kes(outcome === "priceChanged" ? 410 : 380),
        needsContentsCheck: false,
      });
    },
  };
}
