"use client";

import { useMemo } from "react";

import type { Registration, RegistrationPort } from "../../registration/port";
import { RegistrationStatus } from "../../registration/RegistrationStatus";
import { answerFor } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.waitingReview" },
  withDocuments: { label: "demo.state.withDocuments" },
  rejected: { label: "demo.state.refusedDocument" },
  approved: { label: "demo.state.approved" },
  suspended: { label: "demo.state.suspended" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const HOUR = 60 * 60_000;
const waiting: Registration = {
  asOf: DEMO_NOW,
  name: "Grace Njeri",
  phone: "+254700000401",
  legalType: "individual",
  status: "pending",
  documents: null,
  reason: null,
};
const front = { kind: "ID_FRONT", review: "WAITING", reason: null } as const;
const back = { kind: "ID_BACK", review: "WAITING", reason: null } as const;

const samples: Partial<Record<State, Partial<Registration>>> = {
  withDocuments: { documents: [front, back] },
  rejected: {
    documents: [
      { ...front, review: "ACCEPTED" },
      {
        ...back,
        review: "REJECTED",
        reason: "The photo is too dark to read. Take it again in daylight.",
      },
    ],
  },
  approved: { status: "active" },
  suspended: { status: "suspended" },
  stale: { asOf: DEMO_NOW - 6 * HOUR },
};

function Screen({ state, online }: DemoScreenProps<State>) {
  const port = useMemo<RegistrationPort>(
    () => ({
      register: () => Promise.resolve({ organisationId: "sample" }),
      read: () => answerFor(state, { ...waiting, ...samples[state] }),
      sendDocument: () => Promise.resolve({}),
    }),
    [state],
  );
  return <RegistrationStatus port={port} organisationId="sample" online={online} />;
}

export const registrationStatusScreen = demoScreen({
  label: "demo.screen.B1status",
  menuPage: "home",
  states,
  Screen,
});
