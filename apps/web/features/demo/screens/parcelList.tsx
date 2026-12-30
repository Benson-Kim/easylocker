"use client";

import { useMemo, useState } from "react";

import { canOpen } from "../../../lib/navigation/menu";
import { noFilters } from "../../parcels/model";
import { ParcelList } from "../../parcels/ParcelList";
import type { ParcelFilters, ParcelListPort } from "../../parcels/port";
import { currentOrganisation } from "../../shell/model";
import { answerFor } from "../outcomes";
import { samplePages } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  attention: { label: "demo.state.attention" },
  filter: { label: "demo.state.filter" },
  noMatch: { label: "demo.state.noMatch" },
  loading: { label: "demo.state.loading" },
  empty: { label: "demo.state.empty" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offline" },
  unreachable: { label: "demo.state.unreachable", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const NEEDS_ATTENTION = new Set(["BOOKED", "DISPUTED", "RETURNING"]);

function pageFor(state: State, filters: ParcelFilters) {
  const { fresh, lastSync, stale, empty } = samplePages;
  if (state === "empty") return empty;
  const page = state === "offline" ? lastSync : state === "stale" ? stale : fresh;
  const search = filters.search.trim().toLowerCase();
  const parcels = page.parcels.filter(
    ({ status, recipientName, trackingNumber }) =>
      (!filters.needsAttention || NEEDS_ATTENTION.has(status)) &&
      (filters.statuses.length === 0 || filters.statuses.includes(status)) &&
      (recipientName.toLowerCase().includes(search) || trackingNumber.includes(search)),
  );
  return { ...page, parcels };
}

function Screen({ state, session, online }: DemoScreenProps<State>) {
  const [filters, setFilters] = useState<ParcelFilters>({
    ...noFilters,
    needsAttention: state === "attention",
    search: state === "noMatch" ? "Wanjala" : "",
  });
  const port = useMemo<ParcelListPort>(
    () => ({ load: (wanted) => answerFor(state, pageFor(state, wanted)) }),
    [state],
  );
  return (
    <ParcelList
      port={port}
      unsent={[]}
      online={online}
      filters={filters}
      onFilter={setFilters}
      canBook={canOpen("book", currentOrganisation(session).permissions)}
      startsFiltering={state === "filter"}
    />
  );
}

export const parcelListScreen = demoScreen({
  label: "demo.screen.A2",
  menuPage: "parcels",
  states,
  Screen,
});
