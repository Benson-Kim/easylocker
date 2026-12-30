"use client";

import { useMemo } from "react";

import { CaseList } from "../../cases/CaseList";
import { Case } from "../../cases/CaseView";
import type { CaseDetails, CaseEntry, CaseParcel, CasesPort } from "../../cases/port";
import { ReportProblem } from "../../cases/ReportProblem";
import type { ReportOptions } from "../../cases/useReport";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { usePressed } from "../usePressed";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  pickParcel: { label: "demo.state.pickParcel" },
  chooseKind: { label: "demo.state.chooseKind" },
  report: { label: "demo.state.report" },
  fieldErrors: { label: "demo.state.fieldErrors" },
  unknown: { label: "demo.state.unknown" },
  reported: { label: "demo.state.reported" },
  case: { label: "demo.state.case" },
  edited: { label: "demo.state.edited" },
  finished: { label: "demo.state.finished" },
  loading: { label: "demo.state.loading" },
  empty: { label: "demo.state.empty" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;

const joseph: CaseParcel = {
  id: "sample-1",
  trackingNumber: "4818207100553",
  recipientName: "Joseph Barasa",
  destination: "Locker, Kakamega",
  status: "IN_LOCKER",
};
const peter: CaseParcel = {
  id: "sample-4",
  trackingNumber: "4820552819063",
  recipientName: "Peter Kiprono",
  destination: "Door, Eldoret Kapsoya",
  status: "DELIVERED",
};
const entry = (id: string, at: number, isOurs: boolean, message: string): CaseEntry => ({
  id,
  at,
  isOurs,
  person: isOurs ? "Grace Njeri" : null,
  organisation: isOurs ? "Njeri Fabrics" : null,
  message,
  photoNames: isOurs ? ["bag-open.jpg"] : [],
});
const opened = DEMO_NOW - 172 * MINUTE;
const details: CaseDetails = {
  id: "case-1",
  reference: "7K4M2QXR",
  kind: "WRONG_OR_EMPTY",
  status: "IN_PROGRESS",
  parcel: { ...joseph, status: "DISPUTED" },
  changedAt: DEMO_NOW - 2 * HOUR,
  asOf: DEMO_NOW,
  version: 2,
  openedAt: opened,
  canAdd: true,
  entries: [
    entry("e1", opened, true, "The recipient opened the locker and the bag was empty."),
    entry(
      "e2",
      DEMO_NOW - 2 * HOUR,
      false,
      "Thank you. We have asked the rider and are looking at the locker’s record.",
    ),
  ],
};
const newer = entry(
  "e3",
  DEMO_NOW - 3 * MINUTE,
  false,
  "The rider has answered. The dresses are at Kakamega hub.",
);
const cases = [
  { ...details, status: "OPEN" },
  {
    ...details,
    id: "case-2",
    reference: "6H9TDWN4",
    kind: "DAMAGED" as const,
    changedAt: DEMO_NOW - 2 * DAY,
  },
  {
    ...details,
    id: "case-3",
    reference: "5D7RKEY3",
    kind: "PAYMENT" as const,
    status: "RESOLVED",
    parcel: peter,
    changedAt: DEMO_NOW - 9 * DAY,
  },
];

function samplePort(state: State): CasesPort {
  let shown = state === "finished" ? { ...details, status: "RESOLVED", canAdd: false } : details;
  return {
    list: () =>
      answerFor(state, {
        asOf: state === "stale" ? DEMO_NOW - 6 * HOUR : DEMO_NOW,
        cases: state === "empty" ? [] : cases,
        nextCursor: null,
      }),
    read: () => Promise.resolve(shown),
    parcels: (search) =>
      Promise.resolve(
        [joseph, peter].filter(({ recipientName, trackingNumber }) =>
          `${recipientName} ${trackingNumber}`.toLowerCase().includes(search.toLowerCase()),
        ),
      ),
    report: ({ kind }) =>
      state === "unknown"
        ? Promise.reject(noAnswer())
        : Promise.resolve({ ...details, kind, status: "OPEN", changedAt: DEMO_NOW }),
    add: ({ message, version }) => {
      if (state === "edited" && version === details.version) {
        shown = { ...details, version: 3, entries: [...details.entries, newer] };
        return Promise.reject(refusal(409, "stale_version"));
      }
      const mine = { ...entry(`e${version}`, DEMO_NOW, true, message), photoNames: [] };
      shown = { ...shown, version: version + 1, entries: [...shown.entries, mine] };
      return Promise.resolve({});
    },
  };
}

const said = "The recipient opened the locker and the bag was empty.";
const reports: Partial<Record<State, Pick<ReportOptions, "parcel" | "startsWith">>> = {
  pickParcel: { parcel: null },
  chooseKind: { parcel: joseph },
  report: {
    parcel: joseph,
    startsWith: { step: "details", kind: "WRONG_OR_EMPTY", message: said },
  },
  fieldErrors: {
    parcel: joseph,
    startsWith: { step: "details", kind: "WRONG_OR_EMPTY", message: "" },
  },
  unknown: {
    parcel: joseph,
    startsWith: { step: "details", kind: "WRONG_OR_EMPTY", message: said },
  },
  reported: {
    parcel: joseph,
    startsWith: { step: "details", kind: "WRONG_OR_EMPTY", message: said },
  },
};
const PRESSED: readonly State[] = ["fieldErrors", "unknown", "reported", "edited"];
const CASES: readonly State[] = ["case", "edited", "finished"];

function Screen({ state, online }: DemoScreenProps<State>) {
  const port = useMemo(() => samplePort(state), [state]);
  usePressed(PRESSED.includes(state));
  const report = reports[state];
  if (report) return <ReportProblem port={port} online={online} {...report} />;
  if (CASES.includes(state)) {
    return (
      <Case
        port={port}
        caseId="case-1"
        online={online}
        startsWith={state === "edited" ? "Has the rider answered yet?" : ""}
      />
    );
  }
  return <CaseList port={port} online={online} reportHref="/cases/new" />;
}

export const casesScreen = demoScreen({
  label: "demo.screen.C6",
  menuPage: "parcels",
  states,
  Screen,
});
