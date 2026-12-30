"use client";

import { useMemo } from "react";

import { canOpen } from "../../../lib/navigation/menu";
import { Statements } from "../../money/Statements";
import type { MoneyPort, Refund, Statement, StatementPage } from "../../money/port";
import { currentOrganisation } from "../../shell/model";
import { NoPermission } from "../../shell/NoPermission";
import { answerFor, never, noAnswer } from "../outcomes";
import { DEMO_NOW, kes } from "../sampleData";
import { useClicked } from "../usePressed";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  monthEnd: { label: "demo.state.monthEnd" },
  invoiceReplaced: { label: "demo.state.invoiceReplaced" },
  downloading: { label: "demo.state.downloading" },
  downloadFailed: { label: "demo.state.downloadFailed" },
  noRefunds: { label: "demo.state.noRefunds" },
  loading: { label: "demo.state.loading" },
  empty: { label: "demo.state.empty" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const MINUTE = 60_000;
const DAY = 24 * 60 * MINUTE;

const december: Statement = {
  id: "s12",
  month: "2026-12",
  isClosed: false,
  parcels: 38,
  fees: kes(11_420),
  topUps: kes(12_000),
  refunds: kes(250),
  invoice: null,
};
const november: Statement = {
  id: "s11",
  month: "2026-11",
  isClosed: true,
  parcels: 61,
  fees: kes(18_300),
  topUps: kes(18_000),
  refunds: kes(380),
  invoice: { number: "SAMPLE-0011", status: "ISSUED", replacedBy: null },
};
const october: Statement = {
  id: "s10",
  month: "2026-10",
  isClosed: true,
  parcels: 0,
  fees: kes(0),
  topUps: kes(500),
  refunds: kes(0),
  invoice: null,
};
const refunds: readonly Refund[] = [
  {
    id: "r1",
    at: DEMO_NOW - DAY,
    reason: "CANCELLED",
    trackingNumber: "4822110543097",
    amount: kes(250),
    status: "PAID",
    phone: null,
  },
  {
    id: "r2",
    at: DEMO_NOW - 5 * DAY,
    reason: "PAID_TWICE",
    trackingNumber: "4819883417256",
    amount: kes(380),
    status: "PENDING",
    phone: "+254700000401",
  },
  {
    id: "r3",
    at: DEMO_NOW - 12 * DAY,
    reason: "LOST",
    trackingNumber: "4820552819063",
    amount: kes(450),
    status: "UNKNOWN",
    phone: "+254700000401",
  },
];

const page: StatementPage = {
  asOf: DEMO_NOW,
  nextCursor: null,
  statements: [december, november, october],
  refunds,
};
const variants: Partial<Record<State, Partial<StatementPage>>> = {
  monthEnd: { asOf: Date.parse("2027-01-01T00:04:00+03:00") },
  invoiceReplaced: {
    statements: [
      december,
      {
        ...november,
        invoice: { number: "SAMPLE-0011", status: "VOID", replacedBy: "SAMPLE-0014" },
      },
      october,
    ],
  },
  noRefunds: { refunds: [] },
  empty: { statements: [], refunds: [] },
  stale: { asOf: DEMO_NOW - 3 * 60 * MINUTE },
  offline: { asOf: DEMO_NOW - 40 * MINUTE },
};

function samplePort(state: State): Pick<MoneyPort, "statements" | "file"> {
  return {
    statements: () => answerFor(state, { ...page, ...variants[state] }),
    file: (id, which) => {
      if (state === "downloading") return never;
      if (state === "downloadFailed") return Promise.reject(noAnswer());
      const text = "This is a sample. It is not a statement and not a tax invoice.";
      return Promise.resolve(new File([text], `sample-${which}-${id}.txt`, { type: "text/plain" }));
    },
  };
}

const DOWNLOADS: readonly State[] = ["downloading", "downloadFailed"];

function Screen({ state, session, online }: DemoScreenProps<State>) {
  const organisation = currentOrganisation(session);
  const port = useMemo(() => samplePort(state), [state]);
  useClicked(DOWNLOADS.includes(state) ? "main li button.ant-btn, main td button.ant-btn" : null);
  if (state === "noPermission" || !canOpen("money", organisation.permissions)) {
    return <NoPermission page="money" organisationName={organisation.name} goTo="parcels" />;
  }
  return <Statements port={port} online={online} />;
}

export const statementsScreen = demoScreen({
  label: "demo.screen.D4",
  menuPage: "money",
  states,
  Screen,
});
