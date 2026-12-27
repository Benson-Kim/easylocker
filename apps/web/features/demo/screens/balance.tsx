"use client";

import { useRouter } from "next/navigation";
import { useMemo } from "react";

import { useResolveHref } from "../../../components/RouteLink";
import { PAY_FEE_PATH } from "../../../lib/navigation/entries";
import { canOpen } from "../../../lib/navigation/menu";
import { Balance, type BalanceProps } from "../../money/Balance";
import type { BalanceEntry, BalancePage, MoneyPort } from "../../money/port";
import { currentOrganisation } from "../../shell/model";
import { NoPermission } from "../../shell/NoPermission";
import { answerFor } from "../outcomes";
import { DEMO_NOW, kes } from "../sampleData";
import { useClicked } from "../usePressed";
import { askToTopUp } from "./payFee";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  topUp: { label: "demo.state.topUp" },
  topUpOther: { label: "demo.state.topUpOther" },
  topUpWrong: { label: "demo.state.topUpWrong" },
  tooLow: { label: "demo.state.tooLow" },
  owing: { label: "demo.state.owing" },
  large: { label: "demo.state.largeAmounts" },
  manyPages: { label: "demo.state.manyPages" },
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

const entries: readonly BalanceEntry[] = [
  {
    id: "e1",
    kind: "TOP_UP",
    at: DEMO_NOW - MINUTE,
    amount: kes(1_500),
    direction: "in",
    method: "mpesa",
    parcel: null,
    status: "PAID",
  },
  {
    id: "e2",
    kind: "TOP_UP",
    at: DEMO_NOW - 10 * MINUTE,
    amount: kes(500),
    direction: "in",
    method: "airtel",
    parcel: null,
    status: "UNKNOWN",
  },
  {
    id: "e3",
    kind: "FEE",
    at: DEMO_NOW - DAY,
    amount: kes(250),
    direction: "out",
    method: null,
    parcel: { id: "sample-6", trackingNumber: "4822110543097" },
    status: "PAID",
  },
  {
    id: "e4",
    kind: "TOP_UP",
    at: DEMO_NOW - DAY - 40 * MINUTE,
    amount: kes(1_000),
    direction: "in",
    method: "mpesa",
    parcel: null,
    status: "EXPIRED",
  },
  {
    id: "e5",
    kind: "FEE",
    at: DEMO_NOW - 2 * DAY,
    amount: kes(380),
    direction: "out",
    method: null,
    parcel: { id: "sample-2", trackingNumber: "4821664020874" },
    status: "PAID",
  },
  {
    id: "e6",
    kind: "TOP_UP",
    at: DEMO_NOW - 4 * DAY,
    amount: kes(2_000),
    direction: "in",
    method: "bank",
    parcel: null,
    status: "PAID",
  },
];

const page: BalancePage = {
  asOf: DEMO_NOW,
  nextCursor: null,
  balance: kes(1_240),
  due: null,
  blocked: null,
  topUp: { least: kes(10), most: kes(250_000), suggested: [kes(500), kes(1_500)] },
  entries,
};
const large = entries.map((entry) => ({ ...entry, amount: kes(1_234_567) }));

const variants: Partial<Record<State, Partial<BalancePage>>> = {
  empty: { balance: kes(0), entries: [] },
  tooLow: {
    balance: kes(120),
    blocked: { needed: kes(130), what: ["BOOKINGS", "RETURNS"] },
  },
  owing: { balance: kes(-1_500), due: { parcels: 6, amount: kes(1_500) } },
  large: { balance: kes(12_345_678), entries: large },
  manyPages: { nextCursor: "more" },
  stale: { asOf: DEMO_NOW - 3 * 60 * MINUTE },
  offline: { asOf: DEMO_NOW - 40 * MINUTE },
};

const asks: Partial<Record<State, NonNullable<BalanceProps["startsAsking"]>>> = {
  topUp: { typed: "" },
  topUpOther: { typed: "2,000" },
  topUpWrong: { typed: "150.50" },
};

function Screen({ state, session, online }: DemoScreenProps<State>) {
  const organisation = currentOrganisation(session);
  const router = useRouter();
  const toPayment = useResolveHref()(PAY_FEE_PATH);
  const port = useMemo<Pick<MoneyPort, "balance">>(
    () => ({
      balance: (cursor) =>
        answerFor(state, {
          ...page,
          ...variants[state],
          ...(cursor ? { nextCursor: null, entries: entries.slice(2) } : {}),
        }),
    }),
    [state],
  );
  useClicked(state === "topUpWrong" ? "[role=dialog] button.ant-btn-primary" : null);
  if (state === "noPermission" || !canOpen("money", organisation.permissions)) {
    return <NoPermission page="money" organisationName={organisation.name} goTo="parcels" />;
  }
  return (
    <Balance
      port={port}
      online={online}
      startsAsking={asks[state] ?? null}
      onTopUp={(amount) => {
        askToTopUp({ kind: "topUp", amount });
        router.push(toPayment);
      }}
    />
  );
}

export const balanceScreen = demoScreen({
  label: "demo.screen.D2",
  menuPage: "money",
  states,
  Screen,
});
