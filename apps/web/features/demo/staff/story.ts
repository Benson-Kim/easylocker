import type { ParcelDetails } from "../../parcel-detail/port";
import type { OurWord } from "../../problems/port";
import type { CodeRecord, ParcelStory } from "../../staff-parcel/port";
import { DEMO_NOW } from "../sampleData";
import { booked } from "../sampleParcels";
import { COLLEAGUE } from "./StaffDemo";

export const MINUTE = 60_000;
export const HOUR = 60 * MINUTE;
export const DAY = 24 * HOUR;
/** A number that passes its own check, so that the pages take it for one of ours. */
export const SAMPLE_NUMBER = "6923232124075";
export const demoId = (first: string) => `${first}-0000-4000-8000-000000000000`;
export const PARCEL_ID = demoId("6923a701");

const rider = {
  kind: "RIDER",
  organisation: "Mwendo Carriers",
  person: null,
  place: null,
} as const;
const shop = { kind: "LOCATION", organisation: null, person: null, place: "Nakuru" } as const;
const seller = {
  kind: "SELLER",
  organisation: "Njeri Fabrics",
  person: null,
  place: null,
} as const;

export const parcel: ParcelDetails = {
  ...booked,
  id: PARCEL_ID,
  version: 7,
  trackingNumber: SAMPLE_NUMBER,
  status: "AT_POINT",
  bookedAt: DEMO_NOW - 2 * DAY - 5 * HOUR,
  recipient: { name: "Achieng Odhiambo", phone: "+254700000412", email: null },
  destination: {
    kind: "POINT",
    name: "Nakuru",
    address: null,
    place: { area: "Nakuru", status: "active", hours: [] },
  },
  handoffs: [
    {
      movement: "COLLECT",
      from: seller,
      to: rider,
      occurredAt: DEMO_NOW - 2 * DAY - 4 * HOUR,
      recordedAt: DEMO_NOW - 2 * DAY - 4 * HOUR,
      isUnconfirmed: false,
      isOnPaper: false,
      isCorrection: false,
      correctionId: null,
    },
    {
      movement: "TRANSFER",
      from: rider,
      to: shop,
      occurredAt: DEMO_NOW - 2 * DAY - 41 * MINUTE,
      recordedAt: DEMO_NOW - 2 * DAY - 41 * MINUTE,
      isUnconfirmed: false,
      isOnPaper: false,
      isCorrection: false,
      correctionId: null,
    },
  ],
  hasEarlierHandoffs: false,
  pickupDeadline: DEMO_NOW + 6 * DAY,
  deadlinePausedSince: null,
  cancellation: null,
};

export const CODE_ID = demoId("c0de0002");
export const code: CodeRecord = {
  id: CODE_ID,
  version: 3,
  purpose: "handover",
  status: "issued",
  heldBy: "recipient",
  turn: 2,
  wrongTries: 1,
  wrongTriesAllowed: 5,
  madeAt: DEMO_NOW - 3 * HOUR,
  worksUntil: DEMO_NOW + 69 * HOUR,
  isReplaced: false,
};

export const story: ParcelStory = {
  asOf: DEMO_NOW,
  version: 7,
  parcel,
  destinationPlace: { id: demoId("7e0f3a11"), name: "Nakuru", area: "Nakuru" },
  codes: {
    items: [
      code,
      {
        ...code,
        id: demoId("c0de0001"),
        status: "revoked",
        turn: 1,
        wrongTries: 5,
        madeAt: DEMO_NOW - DAY,
        isReplaced: true,
      },
    ],
    hasMore: false,
  },
  problems: [],
  ourWord: null,
};

export const byOurWord: OurWord = {
  giver: { kind: "LOCATION", id: demoId("7e0f3a11") },
  people: [
    { id: COLLEAGUE, name: "Paul Gitonga" },
    { id: demoId("b1000005"), name: "Ruth Wambui" },
  ],
  writtenAt: DEMO_NOW - 5 * HOUR,
  objectUntil: DEMO_NOW + 19 * HOUR,
  said: null,
  saidAt: null,
  isUndone: false,
  answer: null,
  mayStillChange: true,
};

export const disagreeing: ParcelStory = {
  ...story,
  problems: [
    {
      id: demoId("00000004"),
      version: 2,
      kind: "not_holder",
      status: "in_review",
      parcelId: PARCEL_ID,
      deviceId: demoId("2bc4d118"),
      missing: null,
      personId: null,
      objection: null,
      unlikeCorrection: null,
      answer: null,
      reviewerName: null,
      reviewerId: COLLEAGUE,
      raisedAt: DEMO_NOW - 5 * HOUR,
      dueAt: null,
      settled: null,
    },
  ],
};

/** What the server tells about a buyer only when somebody asks. */
export const readContact = () => Promise.resolve({ phone: "+254700000412", email: null });
