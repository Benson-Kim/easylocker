import type { SyncState } from "../../components/syncNotices";
import { type Clock, systemClock } from "../../lib/clock/ClockProvider";
import type { Money } from "../../lib/format/values";
import type { RoleKey } from "../../lib/navigation/roles";
import type { BookingEdit } from "../booking-edit/model";
import type { ParcelPage, UnsentBooking } from "../parcels/port";
import type { PaymentSnapshot } from "../payment/port";
import type { Session, SessionOrganisation } from "../shell/model";
import { samplePermissions } from "./samplePermissions";

export const DEMO_TIME_ZONE = "Africa/Nairobi";

const at = (time: string) => Date.parse(`2026-12-24T${time}:00+03:00`);
const on = (day: number) => Date.parse(`2026-12-${day}T10:00:00+03:00`);
export const DEMO_NOW = at("14:12");
const openedAt = systemClock();
/** Starts at the sample time and then runs, because some of what pages do depends on time passing. */
export const demoClock: Clock = () => DEMO_NOW + systemClock() - openedAt;

const kes = (shillings: number): Money => ({ minor: shillings * 100, currency: "KES" });

function organisation(id: string, name: string, roles: readonly RoleKey[]): SessionOrganisation {
  return {
    id,
    name,
    roles,
    permissions: [...new Set(roles.flatMap((role) => samplePermissions[role]))],
    timeZone: DEMO_TIME_ZONE,
  };
}

const OPERATOR = "Mfano Parcels";

const people = {
  seller: {
    name: "Grace Njeri",
    organisations: [
      organisation("njeri-fabrics", "Njeri Fabrics", ["seller_admin"]),
      organisation("umoja-cooperative", "Umoja Cooperative", ["seller_staff"]),
      organisation("mwendo-carriers", "Mwendo Carriers", ["carrier_dispatcher"]),
    ],
  },
  sellerStaff: {
    name: "Samuel Njoroge",
    organisations: [organisation("njeri-fabrics", "Njeri Fabrics", ["seller_staff"])],
  },
  dispatcher: {
    name: "Amina Said",
    organisations: [organisation("mwendo-carriers", "Mwendo Carriers", ["carrier_dispatcher"])],
  },
  operations: {
    name: "Kevin Barasa",
    organisations: [organisation("operator", OPERATOR, ["operations"])],
  },
  support: {
    name: "Lydia Chebet",
    organisations: [organisation("operator", OPERATOR, ["support"])],
  },
  finance: {
    name: "Moses Kariuki",
    organisations: [organisation("operator", OPERATOR, ["finance"])],
  },
  admin: {
    name: "Ruth Akinyi",
    organisations: [organisation("operator", OPERATOR, ["system_admin"])],
  },
  twoRoles: {
    name: "Daniel Otieno",
    organisations: [
      organisation("operator", OPERATOR, ["support", "finance"]),
      organisation("umoja-cooperative", "Umoja Cooperative", ["seller_admin"]),
    ],
  },
} satisfies Record<string, { name: string; organisations: SessionOrganisation[] }>;

export type PersonId = keyof typeof people;
export const PERSON_IDS = Object.keys(people) as PersonId[];

export function sampleSession(personId: PersonId, organisationId: string | null): Session {
  const person: { name: string; organisations: SessionOrganisation[] } = people[personId];
  const [first] = person.organisations;
  if (!first) throw new Error(`Sample person ${personId} belongs to no organisation`);
  const chosen = person.organisations.find(({ id }) => id === organisationId) ?? first;
  return {
    personName: person.name,
    organisations: person.organisations,
    currentOrganisationId: chosen.id,
    supportPhone: "+254 700 000 000",
  };
}

const parcels: ParcelPage["parcels"] = [
  {
    id: "sample-1",
    trackingNumber: "4821709355128",
    recipientName: "Achieng Odhiambo",
    destination: { kind: "locker", place: "Kisumu Mega Plaza" },
    status: "IN_LOCKER",
    deliveryUnconfirmed: false,
    payOnDelivery: null,
    payOnDeliveryStatus: null,
    bookedAt: on(22),
  },
  {
    id: "sample-2",
    trackingNumber: "4821664020874",
    recipientName: "Brian Mutua",
    destination: { kind: "door", place: "Thika Section 9" },
    status: "OUT_FOR_DELIVERY",
    deliveryUnconfirmed: false,
    payOnDelivery: kes(2_400),
    payOnDeliveryStatus: "EXPECTED",
    bookedAt: on(23),
  },
  {
    id: "sample-3",
    trackingNumber: "4820991763414",
    recipientName: "Halima Yusuf",
    destination: { kind: "point", place: "Nakuru" },
    status: "AT_POINT",
    deliveryUnconfirmed: true,
    payOnDelivery: kes(1_150),
    payOnDeliveryStatus: "EXPECTED",
    bookedAt: on(22),
  },
  {
    id: "sample-4",
    trackingNumber: "4820552819063",
    recipientName: "Peter Kiprono",
    destination: { kind: "point", place: "Eldoret Kapsoya" },
    status: "AT_POINT",
    deliveryUnconfirmed: false,
    payOnDelivery: kes(3_500),
    payOnDeliveryStatus: "CLAIMED_PAID",
    bookedAt: on(20),
  },
  {
    id: "sample-5",
    trackingNumber: "4819883417256",
    recipientName: "Mercy Chebet",
    destination: { kind: "point", place: "Kericho Town" },
    status: "RETURNING",
    deliveryUnconfirmed: false,
    payOnDelivery: kes(1_300),
    payOnDeliveryStatus: "DISPUTED",
    bookedAt: on(14),
  },
  {
    id: "sample-6",
    trackingNumber: "4822110543097",
    recipientName: "Samuel Kariuki",
    destination: { kind: "locker", place: "Nairobi CBD" },
    status: "BOOKED",
    deliveryUnconfirmed: false,
    payOnDelivery: null,
    payOnDeliveryStatus: null,
    bookedAt: on(24),
  },
];

export const samplePages = {
  fresh: { asOf: DEMO_NOW, parcels, nextCursor: null },
  lastSync: { asOf: at("13:32"), parcels, nextCursor: null },
  stale: { asOf: at("13:40"), parcels, nextCursor: null },
  empty: { asOf: DEMO_NOW, parcels: [], nextCursor: null },
} satisfies Record<string, ParcelPage>;

const unsent: readonly UnsentBooking[] = [
  {
    key: "draft-1",
    href: "/book?draft=draft-1",
    recipientName: "Faith Wanjiku",
    destination: { kind: "point", place: "Nyeri" },
    payOnDelivery: null,
    savedAt: at("14:08"),
    state: "NOT_SENT",
  },
  {
    key: "draft-2",
    href: "/book?draft=draft-2",
    recipientName: "Ali Hassan",
    destination: { kind: "door", place: "Mombasa Nyali" },
    payOnDelivery: kes(1_800),
    savedAt: at("13:51"),
    state: "NOT_SENT",
  },
];

export const sampleUnsent = {
  none: [],
  both: unsent,
  oneSending: unsent.slice(0, 1).map((booking) => ({ ...booking, state: "SENDING" as const })),
  oneRefused: unsent.slice(0, 1).map((booking) => ({ ...booking, state: "REFUSED" as const })),
  oneNoReply: unsent.slice(0, 1).map((booking) => ({ ...booking, state: "NO_REPLY" as const })),
} satisfies Record<string, readonly UnsentBooking[]>;

const settled: SyncState = {
  online: true,
  waiting: 0,
  sending: null,
  sent: null,
  refused: null,
  noReply: 0,
  lastSyncedAt: DEMO_NOW,
};

export const sampleSync = {
  settled,
  offlineEmpty: { ...settled, online: false, lastSyncedAt: at("13:32") },
  offline: { ...settled, online: false, waiting: 2, lastSyncedAt: at("13:32") },
  sending: { ...settled, sending: { done: 1, total: 2 } },
  sent: { ...settled, sent: { count: 2, at: DEMO_NOW } },
  refused: {
    ...settled,
    refused: { count: 1, fix: "recipientPhone", reference: "E9TR4KWB" },
  },
  noReply: { ...settled, noReply: 1 },
} satisfies Record<string, SyncState>;

export const sampleEdit: BookingEdit = {
  base: { version: 3, values: { recipientPhone: "0700 000 400", riderNote: "" } },
  draft: { recipientPhone: "0700 000 412", riderNote: "Call when at the gate" },
  saved: {
    version: 4,
    values: { recipientPhone: "0700 000 421", riderNote: "" },
    savedAt: at("14:09"),
    savedBy: { kind: "colleague", name: "Samuel Njoroge" },
  },
};

export const sampleEditedParcel = {
  trackingNumber: "4821664020874",
  recipientName: "Brian Mutua",
};

export const samplePayment: PaymentSnapshot = {
  status: "UNKNOWN",
  asOf: at("14:11"),
  amount: kes(380),
  recipientName: "Brian Mutua",
  promptSentAt: at("14:02"),
  reference: "P3HX8RTC",
};

export const SAMPLE_ERROR_REFERENCE = "E7K4MQ29";
