"use client";

import { useMemo } from "react";

import { TILL_PATH } from "../../../lib/navigation/entries";
import { canOpen } from "../../../lib/navigation/menu";
import { PayOnDelivery } from "../../pay-on-delivery/PayOnDelivery";
import type {
  AnswerKind,
  DuePayment,
  PayeeTill,
  PaymentPage,
  PayOnDeliveryPort,
} from "../../pay-on-delivery/port";
import { currentOrganisation } from "../../shell/model";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { kes } from "../sampleParcels";
import { useAnsweredYes } from "../usePressed";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  confirmAsk: { label: "demo.state.confirmAsk" },
  confirmed: { label: "demo.state.confirmed" },
  notReceivedAsk: { label: "demo.state.notReceivedAsk" },
  waiveAsk: { label: "demo.state.waiveAsk" },
  unknown: { label: "demo.state.answerUnknown" },
  edited: { label: "demo.state.answeredFirst" },
  claimedMeanwhile: { label: "demo.state.claimedMeanwhile" },
  manyPages: { label: "demo.state.manyPages" },
  loading: { label: "demo.state.loading" },
  empty: { label: "demo.state.empty" },
  noTill: { label: "demo.state.noTill" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;

function samplePayments(seesTill: boolean) {
  const till: PayeeTill = seesTill ? { number: "000000" } : { endsIn: "00" };
  const claimed: DuePayment = {
    parcelId: "sample-4",
    version: 2,
    status: "CLAIMED_PAID",
    trackingNumber: "4820552819063",
    recipientName: "Peter Kiprono",
    amount: kes(3_500),
    till,
    bookedAt: DEMO_NOW - 4 * DAY,
    claimedAt: DEMO_NOW - 20 * MINUTE,
    pausedSince: DEMO_NOW - 5 * MINUTE,
    answer: null,
  };
  const expected: DuePayment = {
    ...claimed,
    parcelId: "sample-2",
    version: 1,
    status: "EXPECTED",
    trackingNumber: "4821664020874",
    recipientName: "Brian Mutua",
    amount: kes(1_500),
    bookedAt: DEMO_NOW - DAY,
    claimedAt: null,
    pausedSince: null,
  };
  const confirmed: DuePayment = {
    ...expected,
    parcelId: "sample-10",
    version: 3,
    status: "CONFIRMED",
    trackingNumber: "4819550207330",
    recipientName: "Rose Akinyi",
    amount: kes(1_200),
    answer: { at: DEMO_NOW - 3 * DAY, by: "you", reason: null, note: null },
  };
  const all: readonly DuePayment[] = [
    claimed,
    {
      ...claimed,
      parcelId: "sample-11",
      trackingNumber: "4820331601186",
      recipientName: "Lucy Atieno",
      amount: kes(950),
      claimedAt: DEMO_NOW - 3 * MINUTE,
      pausedSince: null,
    },
    expected,
    {
      ...expected,
      parcelId: "sample-3",
      trackingNumber: "4820991763414",
      recipientName: "Halima Yusuf",
      amount: kes(1_150),
      bookedAt: DEMO_NOW - 2 * DAY,
    },
    confirmed,
    {
      ...confirmed,
      parcelId: "sample-5",
      status: "DISPUTED",
      trackingNumber: "4819883417256",
      recipientName: "Mercy Chebet",
      amount: kes(1_300),
      answer: { at: DEMO_NOW - DAY, by: "colleague", reason: null, note: null },
    },
    {
      ...confirmed,
      parcelId: "sample-12",
      status: "WAIVED",
      trackingNumber: "4819027740161",
      recipientName: "Joyce Muthoni",
      amount: kes(700),
      answer: {
        at: DEMO_NOW - 2 * HOUR,
        by: "you",
        reason: "OTHER",
        note: "She brought the cash to the shop.",
      },
    },
  ];
  return { all, claimed, expected };
}

type Samples = ReturnType<typeof samplePayments>;

const asks: Partial<Record<State, { kind: AnswerKind; of: "claimed" | "expected" }>> = {
  confirmAsk: { kind: "confirm", of: "claimed" },
  confirmed: { kind: "confirm", of: "claimed" },
  notReceivedAsk: { kind: "dispute", of: "claimed" },
  waiveAsk: { kind: "waive", of: "claimed" },
  unknown: { kind: "confirm", of: "claimed" },
  edited: { kind: "confirm", of: "claimed" },
  claimedMeanwhile: { kind: "confirm", of: "expected" },
};
const ANSWERED: readonly State[] = ["confirmed", "unknown", "edited", "claimedMeanwhile"];
const NOTHING: readonly State[] = ["empty", "noTill"];

/** What was there already when the answer arrived. */
function foundInstead(state: State, { claimed, expected }: Samples): DuePayment | null {
  if (state === "edited") {
    const answer = {
      at: DEMO_NOW - 3 * MINUTE,
      by: "colleague",
      reason: null,
      note: null,
    } as const;
    return { ...claimed, version: 3, status: "CONFIRMED", pausedSince: null, answer };
  }
  return state === "claimedMeanwhile"
    ? { ...expected, version: 2, status: "CLAIMED_PAID", claimedAt: DEMO_NOW - MINUTE }
    : null;
}

function samplePort(state: State, samples: Samples): PayOnDeliveryPort {
  const instead = foundInstead(state, samples);
  let payments: readonly DuePayment[] = NOTHING.includes(state) ? [] : samples.all;
  const replace = (next: DuePayment) => {
    payments = payments.map((one) => (one.parcelId === next.parcelId ? next : one));
  };
  const page = (cursor: string | null): PaymentPage => ({
    asOf: state === "stale" ? DEMO_NOW - 3 * HOUR : DEMO_NOW,
    payments: state !== "manyPages" ? payments : cursor ? payments.slice(3) : payments.slice(0, 3),
    nextCursor: state === "manyPages" && cursor === null ? "2" : null,
    hasTill: payments.length === 0 ? state !== "noTill" : null,
  });
  return {
    load: (cursor) => answerFor(state, null).then(() => page(cursor)),
    answer: ({ parcelId, version, answer }) => {
      if (state === "unknown") return Promise.reject(noAnswer());
      if (instead) {
        replace(instead);
        return Promise.reject(refusal(409, "stale_version"));
      }
      const status = { confirm: "CONFIRMED", dispute: "DISPUTED", waive: "WAIVED" } as const;
      const answered = { version: version + 1, status: status[answer.kind], at: DEMO_NOW };
      const { reason, note } = answer.kind === "waive" ? answer : { reason: null, note: null };
      payments = payments.map((one) =>
        one.parcelId === parcelId
          ? {
              ...one,
              ...answered,
              pausedSince: null,
              answer: { ...answered, by: "you", reason, note },
            }
          : one,
      );
      return Promise.resolve(answered);
    },
    inClash: () => instead,
  };
}

function Screen({ state, session, online }: DemoScreenProps<State>) {
  const seesTill = canOpen("organisation", currentOrganisation(session).permissions);
  const samples = useMemo(() => samplePayments(seesTill), [seesTill]);
  const port = useMemo(() => samplePort(state, samples), [state, samples]);
  useAnsweredYes(ANSWERED.includes(state));
  const ask = asks[state];
  return (
    <PayOnDelivery
      port={port}
      online={online}
      tillHref={seesTill ? TILL_PATH : null}
      startsAsking={ask ? { kind: ask.kind, payment: samples[ask.of] } : null}
    />
  );
}

export const payOnDeliveryScreen = demoScreen({
  label: "demo.screen.D3",
  menuPage: "payOnDelivery",
  states,
  Screen,
});
