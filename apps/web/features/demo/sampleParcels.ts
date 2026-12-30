import type { Money } from "../../lib/format/values";
import type { Handoff, ParcelDetails, Party, PartyKind } from "../parcel-detail/port";
import { DEMO_NOW } from "./sampleData";

export const kes = (shillings: number): Money => ({ minor: shillings * 100, currency: "KES" });
const on = (day: number, time: string) => Date.parse(`2026-12-${day}T${time}:00+03:00`);

function party(kind: PartyKind, more: Partial<Party> = {}): Party {
  return { kind, organisation: null, person: null, place: null, ...more };
}
const seller = party("SELLER", { organisation: "Njeri Fabrics", person: "Grace Njeri" });
const rider = party("RIDER", { organisation: "Mwendo Carriers" });
const at = (place: string) => party("LOCATION", { place });

function handoff(
  movement: Handoff["movement"],
  from: Party,
  to: Party,
  occurredAt: number,
  more: Partial<Handoff> = {},
): Handoff {
  const recordedAt = occurredAt + 60_000;
  return {
    movement,
    from,
    to,
    occurredAt,
    recordedAt,
    isUnconfirmed: false,
    isOnPaper: false,
    isCorrection: false,
    correctionId: null,
    ...more,
  };
}

const everyDay = Array.from({ length: 7 }, (_, weekday) => ({
  weekday,
  opens: "06:00",
  closes: "22:00",
}));

const collected = handoff("COLLECT", seller, rider, on(22, "11:40"), { isOnPaper: true });

export const inLocker: ParcelDetails = {
  id: "sample-1",
  version: 7,
  asOf: DEMO_NOW,
  trackingNumber: "4821709355128",
  status: "IN_LOCKER",
  service: "NEXT_DAY",
  bookedAt: on(22, "09:14"),
  recipient: { name: "Achieng Odhiambo", phone: "+254700000412", email: null },
  destination: {
    kind: "LOCKER",
    name: "Kisumu Mega Plaza",
    address: null,
    place: { area: "Kisumu", status: "active", hours: everyDay },
  },
  size: { lengthMm: 550, widthMm: 350, heightMm: 160, weightG: 5_000 },
  contents: "2 cotton dresses",
  declaredValue: kes(2_400),
  payOnDelivery: null,
  payOnDeliveryStatus: null,
  price: {
    total: kes(250),
    lines: [
      { kind: "collect", amount: kes(80) },
      { kind: "line_haul", amount: kes(120) },
      { kind: "locker_handling", amount: kes(50) },
    ],
  },
  handoffs: [
    collected,
    handoff("TRANSFER", rider, at("Nairobi hub"), on(22, "13:05")),
    handoff("TRANSFER", rider, at("Kisumu hub"), on(23, "06:50")),
    handoff(
      "DEPOSIT",
      rider,
      party("COMPARTMENT", { place: "Kisumu Mega Plaza" }),
      on(24, "10:20"),
    ),
  ],
  hasEarlierHandoffs: false,
  pickupDeadline: on(27, "18:00"),
  deadlinePausedSince: null,
  failedAttempts: 0,
  cancellation: null,
  canCancel: false,
  refundOnCancel: null,
  canRequestReturn: true,
  askedBack: null,
  needsContentsCheck: false,
  isDroppedOff: false,
  collectedFrom: "River Road",
};

export const booked: ParcelDetails = {
  ...inLocker,
  id: "sample-6",
  version: 1,
  trackingNumber: "4822110543097",
  status: "BOOKED",
  bookedAt: on(24, "09:14"),
  recipient: { name: "Samuel Kariuki", phone: "+254700000418", email: null },
  destination: {
    kind: "LOCKER",
    name: "Nairobi CBD",
    address: null,
    place: { area: "Nairobi", status: "active", hours: everyDay },
  },
  payOnDelivery: null,
  handoffs: [],
  pickupDeadline: null,
  canCancel: true,
  refundOnCancel: inLocker.price.total,
  canRequestReturn: false,
};

export const unconfirmed: ParcelDetails = {
  ...inLocker,
  id: "sample-3",
  trackingNumber: "4820991763414",
  status: "OUT_FOR_DELIVERY",
  recipient: { name: "Halima Yusuf", phone: "+254700000447", email: null },
  destination: {
    kind: "POINT",
    name: "Nakuru, Kenyatta Avenue",
    address: null,
    place: { area: "Nakuru", status: "active", hours: everyDay.slice(0, 6) },
  },
  payOnDelivery: kes(1_150),
  payOnDeliveryStatus: "EXPECTED",
  handoffs: [
    collected,
    handoff("TRANSFER", rider, at("Nakuru, Kenyatta Avenue"), on(23, "16:48"), {
      isUnconfirmed: true,
    }),
  ],
  pickupDeadline: null,
  canRequestReturn: false,
};

export const cancelled: ParcelDetails = {
  ...booked,
  version: 2,
  status: "CANCELLED",
  canCancel: false,
  cancellation: { reason: "SOLD_ELSEWHERE", note: "Sold to a neighbour." },
};

/** At a point, where the buyer says they paid and has been told to wait for the seller. */
export const claimed: ParcelDetails = {
  ...inLocker,
  id: "sample-4",
  trackingNumber: "4820552819063",
  status: "AT_POINT",
  recipient: { name: "Peter Kiprono", phone: "+254700000455", email: null },
  destination: {
    kind: "POINT",
    name: "Eldoret, Kapsoya",
    address: null,
    place: { area: "Eldoret", status: "active", hours: everyDay },
  },
  payOnDelivery: kes(3_500),
  payOnDeliveryStatus: "CLAIMED_PAID",
  deadlinePausedSince: DEMO_NOW - 5 * 60_000,
  handoffs: [collected, handoff("TRANSFER", rider, at("Eldoret, Kapsoya"), on(23, "16:48"))],
  canRequestReturn: false,
};
