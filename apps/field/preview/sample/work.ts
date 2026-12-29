import type { Position } from "../../src/offline/wire/payloads";
import { notYetAvailable } from "../../src/work/notYetAvailable";
import { answered, NOT_AVAILABLE } from "../../src/work/answer";
import { VISIT_RULES } from "../../src/work/visits";
import type { Person } from "../../src/server/session";
import type {
  Job,
  JobParcel,
  KeptVisit,
  Notice,
  Offer,
  ServerWork,
  Shift,
  Trip,
  TripStop,
} from "../../src/work/ports";

/** Thursday 24 December 2026, 14:12 in Nairobi. */
export const NOW = Date.UTC(2026, 11, 24, 11, 12);
export const at = (hour: number, minute = 0) => Date.UTC(2026, 11, 24, hour - 3, minute);

export const RIDER: Person = {
  id: "rider-1",
  name: "Kevin Otieno",
  worksFor: "Mwendo Carriers",
  role: "RIDER",
  ending: "471",
};

const small = {
  name: "Small",
  size: { lengthMm: 300, widthMm: 250, heightMm: 100, weightG: 5_000 },
};

const parcel = (
  parcelId: string,
  trackingNumber: string,
  contents: string,
  more: Partial<JobParcel> = {},
): JobParcel => ({
  parcelId,
  trackingNumber,
  contents,
  booked: small,
  blockedBy: null,
  isSealed: false,
  ...more,
});

const PIN: Position = { lat_e7: -10_333_000, lon_e7: 370_693_000, accuracy_m: 10 };

export const brian: Job = {
  id: "job-brian",
  kind: "DELIVER",
  person: "Brian Mutua",
  place: {
    name: "Thika Section 9",
    directions: "Blue gate after the church. Ask at the kiosk.",
    pin: { position: PIN, checkedBy: "Brian" },
    opensAtMs: null,
  },
  parcels: [parcel("p-brian", "4821664055237", "2 cotton dresses")],
  byMs: at(16),
  payToSeller: { amount: "KES 1,500", kind: "TILL", number: "000 000", name: "Njeri Fabrics" },
  change: null,
};

export const peter: Job = {
  ...brian,
  id: "job-peter",
  person: "Peter Kiprono",
  place: {
    name: "Thika Landless",
    directions: "Near the water tank, brown door",
    pin: null,
    opensAtMs: null,
  },
  parcels: [parcel("p-peter", "4820552831074", "1 pair of shoes")],
  byMs: at(17),
  payToSeller: null,
};

export const njeri: Job = {
  ...brian,
  id: "job-njeri",
  kind: "COLLECT",
  person: "Njeri Fabrics",
  place: {
    name: "Thika, Commercial Street",
    directions: "Second floor, above the chemist",
    pin: { position: PIN, checkedBy: null },
    opensAtMs: null,
  },
  parcels: [
    parcel("p-dress", "4821709364412", "2 cotton dresses"),
    parcel("p-cloth", "4820331649520", "1 table cloth", { blockedBy: "FEE" }),
    parcel("p-shoes", "4819883402760", "1 pair of shoes", { blockedBy: "FIRST_PARCEL" }),
  ],
  byMs: at(15),
  payToSeller: null,
};

const stop = (job: Job, more: Partial<TripStop> = {}): TripStop => ({
  jobId: job.id,
  person: job.person,
  area: job.place.name,
  byMs: job.byMs,
  parcels: job.parcels.map(({ parcelId, trackingNumber }) => ({ parcelId, trackingNumber })),
  isDone: false,
  ...more,
});

/** The first load is in the bag. The second one waits at the hub. */
export const trips: readonly Trip[] = [
  {
    id: "trip-1",
    number: 1,
    version: 1,
    from: "Thika hub",
    leaveByMs: at(11),
    isCancelled: false,
    stops: [stop(brian), stop(peter)],
    fit: "FITS",
  },
  {
    id: "trip-2",
    number: 2,
    version: 1,
    from: "Thika hub",
    leaveByMs: at(16, 30),
    isCancelled: false,
    stops: [
      stop(brian, {
        jobId: "job-halima",
        person: "Halima Yusuf",
        area: "Makongeni",
        parcels: [{ parcelId: "p-dress", trackingNumber: "4821709364412" }],
      }),
      stop(peter, {
        jobId: "job-lucy",
        person: "Lucy Atieno",
        area: "Kiganjo",
        parcels: [
          { parcelId: "p-cloth", trackingNumber: "4820331649520" },
          { parcelId: "p-shoes", trackingNumber: "4819883402760" },
        ],
      }),
    ],
    fit: "TIGHT",
  },
];

export const offer: Offer = {
  id: "offer-1",
  job: { ...brian, id: "job-new" },
  from: "Thika hub",
  distanceKm: 3,
  pay: "KES 180",
  payWhenNobodyAnswers: null,
  answerByMs: at(14, 30),
  isGiven: false,
};

export const shift: Shift = {
  state: "ON",
  startedAtMs: at(7, 58),
  plannedEndMs: at(17),
  jobs: 9,
  area: "Thika",
  delivered: 5,
  handedIn: 8,
  notDelivered: 1,
};

export const notices: readonly Notice[] = [
  {
    id: "n1",
    kind: "MONEY",
    title: "The seller confirmed the money",
    line: "Brian Mutua. You can hand over",
    atMs: at(14, 11),
    isNew: true,
    parcelId: "p-brian",
  },
  {
    id: "n2",
    kind: "RECORD",
    title: "Your record was accepted",
    line: "The one from 22 December",
    atMs: at(-7, 5),
    isNew: false,
    parcelId: null,
  },
];

const kept = (id: string, more: Partial<KeptVisit>): KeptVisit => ({
  id,
  parcelId: "p-peter",
  reason: "NOT_ANSWERING",
  arrivedAtMs: at(10, 2),
  endedAtMs: at(10, 12),
  waitedMs: 10 * 60_000,
  calls: 3,
  distanceM: 12,
  pay: "DUE",
  paidWith: null,
  missing: [],
  decidedAtMs: null,
  decidedBecause: null,
  ...more,
});

/** One of each way that a visit can count. */
export const keptVisits: readonly KeptVisit[] = [
  kept("due", {}),
  kept("look", {
    parcelId: "p-brian",
    waitedMs: 5 * 60_000,
    calls: 1,
    distanceM: 640,
    pay: "LOOK",
    missing: ["WAIT", "CALLS", "FAR"],
    endedAtMs: at(9, 30),
  }),
  kept("not-due", {
    reason: "LEFT_EARLY",
    waitedMs: 2 * 60_000,
    pay: "NOT_DUE",
    missing: ["LEFT_EARLY"],
    endedAtMs: at(9),
  }),
  kept("with-stop", { parcelId: "p-other", pay: "WITH_STOP", paidWith: "due" }),
  kept("with-another", { pay: "WITH_ANOTHER", paidWith: "gone", endedAtMs: at(-10) }),
  kept("decided", {
    reason: "OTHER",
    arrivedAtMs: null,
    waitedMs: null,
    calls: null,
    distanceM: null,
    missing: ["NOT_SAID", "OTHER"],
    decidedAtMs: at(8, 40),
    decidedBecause: "The guard at the gate confirmed that you were there.",
    endedAtMs: at(-9),
  }),
];

/** A server that can do everything, for looking at the screens. The app never sees it. */
export function sampleServer(nowMs: () => number): ServerWork {
  const jobs = [peter, brian, njeri];
  return {
    canTakeBackAtDoor: true,
    jobs: {
      work: async () => answered({ jobs, offers: [offer], blocked: null }, nowMs()),
      accept: async () => answered("YOURS", nowMs()),
      decline: async () => answered(true, nowMs()),
      giveTripBack: async () => answered(true, nowMs()),
      giveBack: async () => answered(true, nowMs()),
    },
    shift: {
      read: async () => answered(shift, nowMs()),
      step: async () => answered(shift, nowMs()),
    },
    notices: { list: async () => answered(notices, nowMs()) },
    tell: {
      mySide: async () => answered(true, nowMs()),
      missing: async () => answered("XJDJ 9DCT", nowMs()),
      alarm: async () => answered(true, nowMs()),
      copyOfMyRecords: async () => answered(true, nowMs()),
    },
    codes: { resend: async () => answered(true, nowMs()) },
    calls: { numberFor: async () => NOT_AVAILABLE },
    shop: notYetAvailable.shop,
    visits: {
      list: async () => answered(keptVisits, nowMs()),
      terms: async () => answered(VISIT_RULES, nowMs()),
    },
  };
}
