import { vi } from "vitest";

import { emptyForm, type BookingForm } from "./model";
import type { BookingPort, CollectionAddress, Place, Quote, SavedRecipient } from "./port";

export const doorForm: BookingForm = {
  ...emptyForm,
  name: "Achieng Odhiambo",
  phone: "0712 000 111",
  phoneAgain: "0712 000 111",
  lengthCm: "30",
  widthCm: "20",
  heightCm: "10",
  weightKg: "2",
  contents: "Two dresses",
  declaredValue: "3000",
  refusedGoods: { listVersion: 1, contains: [] },
  acceptsRule: true,
  fromArea: "Westlands",
  toArea: "Thika",
  address: "Section 9, house 4",
  service: "NEXT_DAY",
};

export const saved: SavedRecipient = {
  id: "r1",
  version: 3,
  name: "Achieng Odhiambo",
  phone: "+254712000111",
  email: null,
};

const kes = (shillings: number) => ({ minor: shillings * 100, currency: "KES" });

export function quoteOf(total = 250): Quote {
  return {
    asOf: Date.now(),
    options: [
      {
        quote: { quoteId: "q1", optionId: "o1" },
        service: "NEXT_DAY",
        total: kes(total),
        lines: [
          { kind: "line_haul", amount: kes(total - 50) },
          { kind: "platform_fee", amount: kes(50) },
        ],
        expiresAt: Date.now() + 15 * 60_000,
      },
    ],
    missing: [{ service: "SAME_DAY", reason: "no_rate" }],
  };
}

const big = { lengthMm: 600, widthMm: 400, heightMm: 400, weightG: 20_000 };
const small = { lengthMm: 100, widthMm: 100, heightMm: 100, weightG: 500 };

export function place(id: string, limit: "big" | "small" = "big"): Place {
  return {
    id,
    name: `Place ${id}`,
    area: "Thika",
    address: "Main street",
    landmark: null,
    isOpenNow: true,
    hours: [{ weekday: 0, opens: "08:00", closes: "18:00" }],
    limit: limit === "big" ? big : small,
  };
}

export const collection: CollectionAddress = {
  version: 2,
  area: "Westlands",
  text: "Shop 4",
  landmark: null,
};

export const receipt = {
  parcelId: "p1",
  trackingNumber: "4821709355128",
  status: "BOOKED",
  total: kes(250),
  needsContentsCheck: false,
};

/** A server that says yes to everything. A test replaces the one answer it is about. */
export function fakeBookingPort() {
  return {
    areas: vi.fn<BookingPort["areas"]>(async () => ["Westlands", "Thika", "Nairobi CBD"]),
    refusedGoods: vi.fn<BookingPort["refusedGoods"]>(async () => ({
      version: 1,
      categories: ["CASH", "MEDICINES"],
    })),
    takesPayOnDelivery: vi.fn<BookingPort["takesPayOnDelivery"]>(async () => true),
    collectionAddress: vi.fn<BookingPort["collectionAddress"]>(async () => collection),
    setCollectionAddress: vi.fn<BookingPort["setCollectionAddress"]>(async () => undefined),
    quote: vi.fn<BookingPort["quote"]>(async () => quoteOf()),
    places: vi.fn<BookingPort["places"]>(async () => ({
      asOf: Date.now(),
      items: [place("a"), place("b", "small")],
      nextCursor: null,
    })),
    recipients: vi.fn<BookingPort["recipients"]>(async () => ({
      asOf: Date.now(),
      items: [saved],
      nextCursor: null,
    })),
    saveRecipient: vi.fn<BookingPort["saveRecipient"]>(async () => saved),
    changeRecipient: vi.fn<BookingPort["changeRecipient"]>(async () => saved),
    enterAddress: vi.fn<BookingPort["enterAddress"]>(async () => "address-1"),
    book: vi.fn<BookingPort["book"]>(async () => receipt),
  };
}

export function fakeStorage(): Storage {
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
