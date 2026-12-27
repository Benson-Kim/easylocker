"use client";

import { useMemo, useState } from "react";

import { AddPlace } from "../../places/AddPlace";
import { HoursPage } from "../../places/HoursPage";
import { PlaceList } from "../../places/PlaceList";
import { PlacePage } from "../../places/PlacePage";
import type { Place, PlaceDetails, PlaceFilter, PlacesPort, PlaceStatus } from "../../places/port";
import { TermsPage } from "../../places/TermsPage";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { kes } from "../sampleParcels";
import { demoScreen, type DemoScreenProps } from "../screens/types";
import { decisionIn, type DemoAct, StaffDemo, useActs } from "./StaffDemo";
import { DAY, demoId, HOUR, MINUTE } from "./story";

const nakuru: Place = {
  id: demoId("7e0f3a22"),
  version: 5,
  name: "Nakuru Milimani",
  shortName: "NKR-03",
  kind: "point",
  status: "active",
  address: "Milimani Stationers, Oginga Odinga Avenue",
  landmark: "Opposite the park gate",
  area: "Nakuru",
  lastHeardAt: DEMO_NOW - 2 * MINUTE,
};
const other = (first: string, change: Partial<Place>): Place => ({
  ...nakuru,
  id: demoId(first),
  ...change,
});
const places: readonly Place[] = [
  other("7e0f0001", {
    name: "Thika Section 9",
    shortName: "THK-01",
    area: "Thika",
    status: "offline",
    lastHeardAt: DEMO_NOW - 44 * HOUR,
  }),
  other("7e0f0002", {
    name: "Kericho Town",
    shortName: "KRC-01",
    area: "Kericho",
    status: "draining",
  }),
  other("7e0f0003", {
    name: "Nyeri Highland",
    shortName: "NYR-01",
    area: "Nyeri",
    status: "planned",
    lastHeardAt: null,
  }),
  nakuru,
  other("7e0f0004", { name: "Nakuru hub", shortName: "NKR-HUB", kind: "hub" }),
];

const details: PlaceDetails = {
  ...nakuru,
  asOf: DEMO_NOW,
  can: { takesPayment: false, checksId: true, prints: false, letsBuyerLook: true },
  biggest: { lengthMm: 600, widthMm: 400, heightMm: 400, weightG: 15_000 },
  position: { latitude: -0.2833, longitude: 36.0667 },
  space: { reserved: 4, here: 18, evidence: 0, most: 40 },
  schedule: {
    weekly: [
      ...[0, 1, 2, 3, 4].map((weekday) => ({ weekday, opens: "08:00", closes: "18:30" })),
      { weekday: 5, opens: "09:00", closes: "16:00" },
    ],
    days: [
      { date: "2026-12-25", hours: null },
      { date: "2026-12-31", hours: { opens: "08:00", closes: "13:00" } },
    ],
  },
  terms: {
    state: "agreed",
    version: 2,
    terms: { commission: kes(15), mostParcels: 40, mostDays: 10, from: "2026-10-02" },
  },
  waitingRequestId: null,
  held: null,
};
const planned: PlaceDetails = {
  ...details,
  name: "Nyeri Highland",
  shortName: "NYR-01",
  status: "planned",
  lastHeardAt: null,
  space: { reserved: 0, here: 0, evidence: 0, most: 40 },
};

const nothing: readonly DemoAct[] = [];
const nowhere = () => Promise.reject(noAnswer());
const none: PlacesPort = {
  list: nowhere,
  load: nowhere,
  areas: () =>
    Promise.resolve([
      { name: "Kilimani", town: "Nairobi" },
      { name: "Nyeri", town: "Nyeri" },
    ]),
  add: nowhere,
  setHours: nowhere,
  setTerms: nowhere,
  open: nowhere,
  askToOpen: nowhere,
  close: nowhere,
  reportFault: nowhere,
  clearFault: nowhere,
};

const listStates = {
  ready: { label: "demo.state.ready" },
  noMatch: { label: "demo.staff.noMatch" },
  manyPages: { label: "demo.state.manyPages" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;

function ListScreen(props: DemoScreenProps<keyof typeof listStates>) {
  const { state } = props;
  const [filter, setFilter] = useState<PlaceFilter>({
    status: state === "noMatch" ? "fault" : null,
    kind: null,
  });
  const port = useMemo<PlacesPort>(
    () => ({
      ...none,
      list: async ({ status, kind }) => {
        await answerFor(state, null);
        return {
          asOf: state === "stale" ? DEMO_NOW - 3 * HOUR : DEMO_NOW,
          places: places.filter(
            (one) => (!status || one.status === status) && (!kind || one.kind === kind),
          ),
          nextCursor: state === "manyPages" ? "next" : null,
        };
      },
    }),
    [state],
  );
  return (
    <StaffDemo {...props}>
      <PlaceList port={port} filter={filter} onFilter={setFilter} />
    </StaffDemo>
  );
}

export const placesScreen = demoScreen({
  label: "demo.screen.places",
  menuPage: "places",
  person: "operations",
  states: listStates,
  Screen: ListScreen,
});

const oneStates = {
  placeActive: { label: "demo.staff.placeActive" },
  placePlanned: { label: "demo.staff.placePlanned" },
  placeReady: { label: "demo.staff.placeReady" },
  recordsMissing: { label: "demo.staff.recordsMissing" },
  askOpen: { label: "demo.staff.askOpen" },
  openWaiting: { label: "demo.staff.openWaiting" },
  placeOffline: { label: "demo.staff.placeOffline" },
  placeFault: { label: "demo.staff.placeFault" },
  placeSuspended: { label: "demo.staff.placeSuspended" },
  placeClosing: { label: "demo.staff.placeClosing" },
  placeClosed: { label: "demo.staff.placeClosed" },
  placeUnread: { label: "demo.staff.placeUnread" },
  closeAsk: { label: "demo.staff.closeAsk" },
  faultAsk: { label: "demo.staff.faultAsk" },
  clearAsk: { label: "demo.staff.clearAsk" },
  stateMoved: { label: "demo.staff.stateMoved" },
  answerLost: { label: "demo.staff.answerLost" },
  lostMoved: { label: "demo.staff.lostMoved" },
  readOnly: { label: "demo.staff.readOnly" },
  notThere: { label: "demo.staff.notThere" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type OneState = keyof typeof oneStates;

const statusIn: Partial<Record<OneState, PlaceStatus>> = {
  placeOffline: "offline",
  placeFault: "fault",
  clearAsk: "fault",
  placeSuspended: "suspended",
  placeClosing: "draining",
  placeClosed: "inactive",
};

function shown(state: OneState): PlaceDetails {
  switch (state) {
    case "placePlanned":
      return {
        ...planned,
        schedule: { weekly: [], days: [] },
        terms: { state: "none" },
        space: { reserved: 0, here: 0, evidence: 0, most: null },
      };
    case "placeReady":
    case "recordsMissing":
    case "askOpen":
      return planned;
    case "openWaiting":
      return { ...planned, waitingRequestId: demoId("a9900003") };
    case "placeUnread":
      return { ...details, space: null, schedule: null, terms: null };
    case "placeClosing":
      return {
        ...details,
        status: "draining",
        space: { reserved: 1, here: 2, evidence: 1, most: 40 },
        held: {
          hasMore: false,
          items: [
            { parcelId: demoId("00000a01"), kind: "occupied", since: DEMO_NOW - 2 * DAY },
            { parcelId: demoId("00000a02"), kind: "occupied", since: DEMO_NOW - DAY },
            { parcelId: demoId("00000a03"), kind: "evidence", since: DEMO_NOW - 9 * DAY },
            { parcelId: demoId("00000a04"), kind: "reserved", since: DEMO_NOW - 3 * HOUR },
          ],
        },
      };
    case "stale":
      return { ...details, asOf: DEMO_NOW - 3 * HOUR };
    default:
      return { ...details, status: statusIn[state] ?? "active" };
  }
}

const closing: readonly DemoAct[] = [{ press: "place.close" }];
const closed: readonly DemoAct[] = [...closing, { press: "place.close" }];
const opened: readonly DemoAct[] = [{ press: "place.open" }, { press: "place.open" }];
const acts: Partial<Record<OneState, readonly DemoAct[]>> = {
  recordsMissing: opened,
  askOpen: [...opened, { press: "story.ask.confirm" }],
  closeAsk: closing,
  faultAsk: [{ press: "place.reportFault" }],
  clearAsk: [{ press: "place.clearFault" }],
  stateMoved: closed,
  answerLost: closed,
  lostMoved: [...closed, { press: "staff.lost.look" }],
};

function onePort(state: OneState): PlacesPort {
  let now = shown(state);
  const moveTo = (status: PlaceStatus) => async () => {
    const moved = { ...now, status, version: now.version + 1 };
    if (state === "stateMoved" || state === "lostMoved") now = { ...moved, status: "draining" };
    await decisionIn(state, { stateMoved: "location_status" });
    now = moved;
  };
  return {
    ...none,
    load: () =>
      state === "notThere"
        ? Promise.reject(refusal(404, "not_found"))
        : answerFor(state, null).then(() => now),
    open: () =>
      Promise.reject(
        refusal(409, "location_not_ready", {
          message: "Still missing: active contract, current compliance records.",
        }),
      ),
    askToOpen: () => Promise.resolve({ requestId: demoId("a9900003") }),
    close: moveTo("draining"),
    reportFault: moveTo("fault"),
    clearFault: moveTo("active"),
  };
}

const MAINTENANCE: readonly OneState[] = ["placeFault", "clearAsk", "faultAsk"];

function OneScreen(props: DemoScreenProps<OneState>) {
  const { state } = props;
  const port = useMemo(() => onePort(state), [state]);
  useActs(acts[state] ?? nothing);
  return (
    <StaffDemo
      {...props}
      extra={MAINTENANCE.includes(state) ? ["locations.maintain"] : []}
      without={
        state === "readOnly"
          ? [
              "locations.manage",
              "locations.operate",
              "locations.activate",
              "point_terms.manage",
              "settings.read",
            ]
          : []
      }
    >
      <PlacePage port={port} placeId={nakuru.id} />
    </StaffDemo>
  );
}

export const placeScreen = demoScreen({
  label: "demo.screen.place",
  menuPage: "places",
  person: "operations",
  states: oneStates,
  Screen: OneScreen,
});

const formStates = {
  ready: { label: "demo.state.ready" },
  firstTime: { label: "demo.staff.firstTime" },
  saveAsk: { label: "demo.staff.saveAsk" },
  saved: { label: "demo.staff.saved" },
  changed: { label: "demo.staff.changed" },
  answerLost: { label: "demo.staff.answerLost" },
  placeUnread: { label: "demo.staff.placeUnread" },
  loading: { label: "demo.state.loading" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
} as const;

function formPort(state: string): PlacesPort {
  let now: PlaceDetails =
    state === "firstTime"
      ? shown("placePlanned")
      : state === "placeUnread"
        ? shown("placeUnread")
        : details;
  return {
    ...none,
    load: () => answerFor(state, null).then(() => now),
    setHours: async ({ schedule }) => {
      const moved = { ...now, version: now.version + 1 };
      if (state === "changed") {
        now = { ...moved, schedule: { weekly: details.schedule?.weekly ?? [], days: [] } };
      }
      await decisionIn(state);
      now = { ...moved, schedule };
    },
    setTerms: async ({ terms }) => {
      const version = now.terms?.state === "agreed" ? now.terms.version + 1 : 1;
      if (state === "changed") {
        const theirs = { ...terms, commission: kes(18), mostParcels: 60 };
        now = { ...now, terms: { state: "agreed", version, terms: theirs } };
      }
      await decisionIn(state);
      now = { ...now, terms: { state: "agreed", version, terms } };
    },
  };
}

const hoursStates = { ...formStates, hoursWrong: { label: "demo.staff.hoursWrong" } } as const;
const addDay: DemoAct = { press: "place.hours.addDay" };
const dayTyped: readonly DemoAct[] = [addDay, { fillLast: "date", with: "2027-01-01" }];
const hoursActs: Partial<Record<keyof typeof hoursStates, readonly DemoAct[]>> = {
  saveAsk: [...dayTyped, { press: "staff.save" }],
  saved: [...dayTyped, { press: "staff.save" }, { press: "place.hours.save" }],
  changed: [...dayTyped, { press: "staff.save" }, { press: "place.hours.save" }],
  answerLost: [...dayTyped, { press: "staff.save" }, { press: "place.hours.save" }],
  hoursWrong: [addDay, { fillLast: "time", with: "07:00" }, { press: "staff.save" }],
};

function HoursScreen(props: DemoScreenProps<keyof typeof hoursStates>) {
  const { state } = props;
  const port = useMemo(() => formPort(state), [state]);
  useActs(hoursActs[state] ?? nothing);
  return (
    <StaffDemo {...props}>
      <HoursPage port={port} placeId={nakuru.id} />
    </StaffDemo>
  );
}

export const placeHoursScreen = demoScreen({
  label: "demo.screen.placeHours",
  menuPage: "places",
  person: "operations",
  states: hoursStates,
  Screen: HoursScreen,
});

const termsStates = {
  ...formStates,
  tenfold: { label: "demo.staff.tenfold" },
  tenfoldWrong: { label: "demo.staff.tenfoldWrong" },
} as const;
const paid = (amount: string): DemoAct => ({ fill: "place.terms.paidIn", with: amount });
const save: DemoAct = { press: "staff.save" };
const termsActs: Partial<Record<keyof typeof termsStates, readonly DemoAct[]>> = {
  saveAsk: [paid("18"), save],
  saved: [paid("18"), save, { press: "place.terms.save" }],
  changed: [paid("20"), save, { press: "place.terms.save" }],
  answerLost: [paid("18"), save, { press: "place.terms.save" }],
  tenfold: [paid("150")],
  tenfoldWrong: [paid("150"), save],
};

function TermsScreen(props: DemoScreenProps<keyof typeof termsStates>) {
  const { state } = props;
  const port = useMemo(() => formPort(state), [state]);
  useActs(termsActs[state] ?? nothing);
  return (
    <StaffDemo {...props}>
      <TermsPage port={port} placeId={nakuru.id} />
    </StaffDemo>
  );
}

export const placeTermsScreen = demoScreen({
  label: "demo.screen.placeTerms",
  menuPage: "places",
  person: "operations",
  states: termsStates,
  Screen: TermsScreen,
});

const addStates = {
  ready: { label: "demo.state.ready" },
  emptyForm: { label: "demo.staff.emptyForm" },
  filled: { label: "demo.staff.filled" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
} as const;
const addActs: Partial<Record<keyof typeof addStates, readonly DemoAct[]>> = {
  emptyForm: [save],
  filled: [
    { choose: "places.kind.hub" },
    { fill: "place.add.name", with: "Nyeri hub" },
    { fill: "place.add.shortName", with: "NYR-HUB" },
    { fill: "place.add.address", with: "Kimathi Way 12" },
    { fill: "place.add.landmark", with: "Beside the clock tower" },
    { fill: "place.add.position", with: "-0.4197, 36.9553" },
    { fill: "place.add.length", with: "100" },
    { fill: "place.add.width", with: "80" },
    { fill: "place.add.height", with: "80" },
    { fill: "place.add.weight", with: "30" },
  ],
};

function AddScreen(props: DemoScreenProps<keyof typeof addStates>) {
  const { state } = props;
  useActs(addActs[state] ?? nothing);
  return (
    <StaffDemo {...props}>
      <AddPlace port={none} owner="Mfano Parcels" onAdded={() => undefined} />
    </StaffDemo>
  );
}

export const placeAddScreen = demoScreen({
  label: "demo.screen.placeAdd",
  menuPage: "places",
  person: "operations",
  states: addStates,
  Screen: AddScreen,
});
