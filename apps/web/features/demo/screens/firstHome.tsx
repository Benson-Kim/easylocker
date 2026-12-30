"use client";

import { useMemo } from "react";

import type { HomeSummary, SellerHomePort } from "../../seller-home/port";
import { SellerHome } from "../../seller-home/SellerHome";
import { answerFor } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  approved: { label: "demo.state.approved" },
  refusedDocument: { label: "demo.state.refusedDocument" },
  staff: { label: "demo.state.staff" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const HOUR = 60 * 60_000;

function summaryFor(state: State): HomeSummary {
  return {
    asOf: state === "stale" ? DEMO_NOW - 6 * HOUR : DEMO_NOW,
    hasParcels: false,
    counts: null,
    feeBalance: null,
    claims: null,
    till: state === "approved" ? { number: "000000" } : null,
    refusedDocument:
      state === "refusedDocument" ? "The photo of the back of your ID is too dark." : null,
  };
}

function Screen({ state, online }: DemoScreenProps<State>) {
  const port = useMemo<SellerHomePort>(
    () => ({ load: () => answerFor(state, summaryFor(state)) }),
    [state],
  );
  return (
    <SellerHome
      port={port}
      online={online}
      drafts={0}
      seller={{
        status: state === "approved" ? "active" : "pending",
        canBook: true,
        isAdministrator: state !== "staff",
        registrationHref: "/registration",
      }}
    />
  );
}

export const firstHomeScreen = demoScreen({
  label: "demo.screen.B2",
  menuPage: "home",
  states,
  Screen,
});
