"use client";

import { useMemo } from "react";

import type { ReturnedParcel, ReturnPage, ReturnsPort, ReturnView } from "../../returns/port";
import { Returns } from "../../returns/Returns";
import { answerFor } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  withReasons: { label: "demo.state.withReasons" },
  loading: { label: "demo.state.loading" },
  empty: { label: "demo.state.empty" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const HOUR = 60 * 60_000;
const parcels: readonly ReturnedParcel[] = [
  {
    id: "sample-5",
    trackingNumber: "4819883417256",
    recipientName: "Mercy Chebet",
    status: "RETURNING",
    reason: "NOT_COLLECTED",
    place: "Nakuru hub",
  },
  {
    id: "sample-7",
    trackingNumber: "4819221000410",
    recipientName: "David Omondi",
    status: "RETURNING",
    reason: "REFUSED",
    place: "Rider at Mwendo Carriers",
  },
  {
    id: "sample-8",
    trackingNumber: "4818774500313",
    recipientName: "Joyce Muthoni",
    status: "EXPIRED",
    reason: "NOT_COLLECTED",
    place: "Embu",
  },
  {
    id: "sample-9",
    trackingNumber: "4817903100220",
    recipientName: "Kevin Otieno",
    status: "RETURNED",
    reason: "SELLER_ASKED",
    place: null,
  },
];

function pageFor(state: State, view: ReturnView): ReturnPage {
  const known = state === "withReasons";
  const shown = parcels
    .filter(({ status }) => view === "all" || (view === "returned") === (status === "RETURNED"))
    .map((one) => (known ? one : { ...one, reason: null, place: null }));
  return {
    asOf: state === "stale" ? DEMO_NOW - 3 * HOUR : DEMO_NOW,
    parcels: state === "empty" ? [] : shown,
    nextCursor: null,
  };
}

function Screen({ state, online }: DemoScreenProps<State>) {
  const port = useMemo<ReturnsPort>(
    () => ({ load: (view) => answerFor(state, pageFor(state, view)) }),
    [state],
  );
  return <Returns port={port} online={online} />;
}

export const returnsScreen = demoScreen({
  label: "demo.screen.C5",
  menuPage: "returns",
  states,
  Screen,
});
