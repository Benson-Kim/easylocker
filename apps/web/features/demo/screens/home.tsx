"use client";

import { useMemo } from "react";

import type { HomeSummary, SellerHomePort } from "../../seller-home/port";
import { SellerHome } from "../../seller-home/SellerHome";
import { currentOrganisation } from "../../shell/model";
import { answerFor } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { kes } from "../sampleParcels";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready", sync: "settled" },
  notCounted: { label: "demo.state.notCounted" },
  empty: { label: "demo.state.empty" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offline" },
  unreachable: { label: "demo.state.unreachable", sync: "offline" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const MINUTE = 60_000;
const counted: HomeSummary = {
  asOf: DEMO_NOW,
  hasParcels: true,
  counts: { needsAttention: 5, inTransit: 12, waiting: 4, deliveredThisWeek: 9 },
  feeBalance: kes(1_240),
  claims: { count: 2, amount: kes(4_450), isMore: false },
};
const nothing = { needsAttention: 0, inTransit: 0, waiting: 0, deliveredThisWeek: 0 };

function summaryFor(state: State, seesMoney: boolean): HomeSummary {
  const summary = seesMoney ? counted : { ...counted, feeBalance: null };
  switch (state) {
    case "notCounted":
      return { ...counted, counts: null, feeBalance: null };
    case "empty":
      return { ...summary, counts: nothing, claims: null };
    case "offline":
      return { ...summary, asOf: DEMO_NOW - 40 * MINUTE };
    case "stale":
      return { ...summary, asOf: DEMO_NOW - 32 * MINUTE };
    default:
      return summary;
  }
}

function Screen({ state, session, online }: DemoScreenProps<State>) {
  const { permissions } = currentOrganisation(session);
  const seesMoney = permissions.includes("seller_money.read");
  const port = useMemo<SellerHomePort>(
    () => ({ load: () => answerFor(state, summaryFor(state, seesMoney)) }),
    [state, seesMoney],
  );
  return (
    <SellerHome
      port={port}
      online={online}
      drafts={2}
      seller={{ status: "active", canBook: true, isAdministrator: true, registrationHref: null }}
    />
  );
}

export const homeScreen = demoScreen({
  label: "demo.screen.C1",
  menuPage: "home",
  states,
  Screen,
});
