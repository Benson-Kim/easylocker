"use client";

import { useMemo } from "react";

import { canOpen } from "../../../lib/navigation/menu";
import { PayFee } from "../../fee-payment/PayFee";
import type {
  FeePayment,
  FeePaymentPort,
  MethodKind,
  Offer,
  Purpose,
} from "../../fee-payment/port";
import type { PayFeeOptions } from "../../fee-payment/usePayFee";
import { currentOrganisation } from "../../shell/model";
import { NoPermission } from "../../shell/NoPermission";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW, kes } from "../sampleData";
import { feesDue, sampleOffer, samplePayment } from "../sampleFees";
import { useClicked, usePressed } from "../usePressed";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.payChoose" },
  mpesaPrompt: { label: "demo.state.mpesaPrompt" },
  mpesaNumber: { label: "demo.state.mpesaNumber" },
  airtelPrompt: { label: "demo.state.airtelPrompt" },
  airtelNumber: { label: "demo.state.airtelNumber" },
  bank: { label: "demo.state.bank" },
  badPhone: { label: "demo.state.badPhone" },
  startUnknown: { label: "demo.state.startUnknown" },
  amountChanged: { label: "demo.state.amountChanged" },
  tooLarge: { label: "demo.state.tooLarge" },
  nothingDue: { label: "demo.state.nothingDue" },
  empty: { label: "demo.state.noWayToPay" },
  mpesaWaiting: { label: "demo.state.mpesaWaiting" },
  mpesaInstead: { label: "demo.state.mpesaInstead" },
  mpesaPaid: { label: "demo.state.mpesaPaid" },
  mpesaFailed: { label: "demo.state.mpesaFailed" },
  mpesaCancelled: { label: "demo.state.mpesaCancelled" },
  mpesaTimedOut: { label: "demo.state.mpesaTimedOut" },
  mpesaChecking: { label: "demo.state.mpesaChecking" },
  mpesaNumberWaiting: { label: "demo.state.mpesaNumberWaiting" },
  mpesaNumberTimedOut: { label: "demo.state.mpesaNumberTimedOut" },
  airtelWaiting: { label: "demo.state.airtelWaiting" },
  airtelPaid: { label: "demo.state.airtelPaid" },
  airtelFailed: { label: "demo.state.airtelFailed" },
  airtelCancelled: { label: "demo.state.airtelCancelled" },
  airtelTimedOut: { label: "demo.state.airtelTimedOut" },
  airtelChecking: { label: "demo.state.airtelChecking" },
  bankWaiting: { label: "demo.state.bankWaiting" },
  bankPaid: { label: "demo.state.bankPaid" },
  bankFailed: { label: "demo.state.bankFailed" },
  bankCancelled: { label: "demo.state.bankCancelled" },
  bankTimedOut: { label: "demo.state.bankTimedOut" },
  bankChecking: { label: "demo.state.bankChecking" },
  bankDiffers: { label: "demo.state.bankDiffers" },
  returned: { label: "demo.state.returned" },
  lookFailed: { label: "demo.state.lookFailed" },
  waitingOffline: { label: "demo.state.waitingOffline", sync: "offlineEmpty" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const ago = (minutes: number) => DEMO_NOW - minutes * MINUTE;

const waiting = {};
const paid = { status: "PAID", endedAt: ago(1), receipt: "SAMPLE1234" };
const failed = { status: "FAILED", endedAt: ago(1), reason: "NO_FUNDS" } as const;
const cancelled = { status: "CANCELLED", endedAt: ago(1) };
const timedOut = { status: "EXPIRED", endedAt: DEMO_NOW };
const checking = { status: "UNKNOWN", asOf: ago(1), startedAt: ago(10) };
const typed = { way: "typed" } as const;

const results: Partial<Record<State, readonly [MethodKind, Partial<FeePayment>]>> = {
  mpesaWaiting: ["mpesa", waiting],
  mpesaInstead: ["mpesa", waiting],
  mpesaPaid: ["mpesa", paid],
  mpesaFailed: ["mpesa", failed],
  mpesaCancelled: ["mpesa", cancelled],
  mpesaTimedOut: ["mpesa", timedOut],
  mpesaChecking: ["mpesa", checking],
  mpesaNumberWaiting: ["mpesa", typed],
  mpesaNumberTimedOut: ["mpesa", { ...typed, ...timedOut }],
  airtelWaiting: ["airtel", waiting],
  airtelPaid: ["airtel", paid],
  airtelFailed: ["airtel", { ...failed, reason: "WRONG_PIN" }],
  airtelCancelled: ["airtel", cancelled],
  airtelTimedOut: ["airtel", timedOut],
  airtelChecking: ["airtel", checking],
  bankWaiting: ["bank", waiting],
  bankPaid: ["bank", paid],
  bankFailed: ["bank", { ...failed, reason: "OTHER" }],
  bankCancelled: ["bank", cancelled],
  bankTimedOut: ["bank", { status: "EXPIRED", startedAt: ago(4 * 24 * 60), endedAt: ago(30) }],
  bankChecking: ["bank", { ...checking, startedAt: ago(90) }],
  bankDiffers: ["bank", { ...checking, startedAt: ago(90), received: kes(1_000) }],
  returned: ["mpesa", { ...paid, status: "REFUNDED", startedAt: ago(3 * 24 * 60) }],
  lookFailed: ["mpesa", waiting],
  waitingOffline: ["mpesa", { asOf: ago(3), startedAt: ago(3) }],
};

const starts: Partial<Record<State, PayFeeOptions["startsAt"]>> = {
  mpesaPrompt: { method: "mpesa" },
  mpesaNumber: { method: "mpesa", way: "typed" },
  airtelPrompt: { method: "airtel", phone: "0730 000 401" },
  airtelNumber: { method: "airtel", way: "typed" },
  bank: { method: "bank", way: "typed" },
  badPhone: { method: "mpesa", phone: "0700 000" },
  startUnknown: { method: "mpesa" },
  amountChanged: { method: "mpesa" },
};
const SENDS: readonly State[] = ["badPhone", "startUnknown", "amountChanged"];

const offers: Partial<Record<State, Partial<Offer>>> = {
  empty: { methods: [] },
  nothingDue: { total: kes(0), lines: [] },
  tooLarge: {
    total: kes(412_350),
    lines: [{ kind: "fees", parcels: 1_640, amount: kes(412_350) }],
  },
  stale: { asOf: DEMO_NOW - 3 * HOUR },
  offline: { asOf: ago(40) },
};

/** What was asked for on the balance page, until the server keeps it. */
let asked: Purpose = feesDue;
export const askToTopUp = (purpose: Purpose) => {
  asked = purpose;
};

function samplePort(state: State, purpose: Purpose): FeePaymentPort {
  const result = results[state];
  const payment = result ? samplePayment(...result) : null;
  let reads = 0;
  return {
    offer: () => {
      reads += 1;
      const isNewer = state === "amountChanged" && reads > 2;
      const more = isNewer
        ? {
            total: kes(1_750),
            lines: [{ kind: "fees", parcels: 7, amount: kes(1_750) } as const],
          }
        : offers[state];
      return answerFor(state, sampleOffer(purpose, { ...more, unfinished: payment }));
    },
    start: ({ method, way, amount, phone }) => {
      if (state === "startUnknown") return Promise.reject(noAnswer());
      if (state === "amountChanged") return Promise.reject(refusal(409, "amount_changed"));
      return Promise.resolve(
        samplePayment(method, {
          way,
          amount,
          startedAt: DEMO_NOW,
          ...(phone ? { payerPhone: phone } : {}),
        }),
      );
    },
    read: () =>
      state === "lookFailed"
        ? Promise.reject(noAnswer())
        : Promise.resolve(payment ?? samplePayment("mpesa")),
  };
}

function Screen({ state, session, online }: DemoScreenProps<State>) {
  const organisation = currentOrganisation(session);
  const purpose = state === "ready" ? asked : feesDue;
  const port = useMemo(() => samplePort(state, purpose), [state, purpose]);
  usePressed(SENDS.includes(state) || state === "lookFailed");
  useClicked(state === "mpesaInstead" ? "main button[data-instead]" : null);
  if (state === "noPermission" || !canOpen("money", organisation.permissions)) {
    return <NoPermission page="money" organisationName={organisation.name} goTo="parcels" />;
  }
  const startsAt = starts[state];
  return (
    <PayFee port={port} purpose={purpose} online={online} {...(startsAt ? { startsAt } : {})} />
  );
}

export const payFeeScreen = demoScreen({
  label: "demo.screen.D1",
  menuPage: "money",
  states,
  Screen,
});
