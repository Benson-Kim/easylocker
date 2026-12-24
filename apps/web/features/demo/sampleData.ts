import type { SyncState } from "../../components/syncNotices";
import type { Money } from "../../lib/format/values";
import type { RoleKey } from "../../lib/navigation/roles";
import type { BookingEdit } from "../booking-edit/model";
import type { ParcelPage, UnsentBooking } from "../parcels/port";
import type { PaymentSnapshot } from "../payment/port";
import type { Session, SessionOrganisation } from "../shell/model";
import { samplePermissions } from "./samplePermissions";

export const DEMO_TIME_ZONE = "Africa/Nairobi";

const at = (time: string) => Date.parse(`2026-12-24T${time}:00+03:00`);
export const DEMO_NOW = at("14:12");
export const demoClock = () => DEMO_NOW;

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
    fee: kes(250),
  },
  {
    id: "sample-2",
    trackingNumber: "4821664020874",
    recipientName: "Brian Mutua",
    destination: { kind: "door", place: "Thika Section 9" },
    status: "OUT_FOR_DELIVERY",
    deliveryUnconfirmed: false,
    fee: kes(380),
  },
  {
    id: "sample-3",
    trackingNumber: "4820991763414",
    recipientName: "Halima Yusuf",
    destination: { kind: "point", place: "Nakuru" },
    status: "AT_POINT",
    deliveryUnconfirmed: true,
    fee: kes(300),
  },
  {
    id: "sample-4",
    trackingNumber: "4820552819063",
    recipientName: "Peter Kiprono",
    destination: { kind: "door", place: "Eldoret Kapsoya" },
    status: "DELIVERED",
    deliveryUnconfirmed: false,
    fee: kes(450),
  },
];

export const samplePages = {
  fresh: { asOf: DEMO_NOW, parcels },
  lastSync: { asOf: at("13:32"), parcels },
  stale: { asOf: at("13:40"), parcels },
  empty: { asOf: DEMO_NOW, parcels: [] },
} satisfies Record<string, ParcelPage>;

const unsent: readonly UnsentBooking[] = [
  {
    key: "draft-1",
    recipientName: "Faith Wanjiku",
    destination: { kind: "point", place: "Nyeri" },
    fee: kes(300),
    savedAt: at("14:08"),
    state: "NOT_SENT",
  },
  {
    key: "draft-2",
    recipientName: "Ali Hassan",
    destination: { kind: "door", place: "Mombasa Nyali" },
    fee: kes(520),
    savedAt: at("13:51"),
    state: "NOT_SENT",
  },
];

export const sampleUnsent = {
  none: [],
  both: unsent,
  oneSending: unsent.slice(0, 1).map((booking) => ({ ...booking, state: "SENDING" as const })),
  one: unsent.slice(0, 1),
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
