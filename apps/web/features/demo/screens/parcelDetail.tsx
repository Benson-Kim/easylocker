"use client";

import { useMemo } from "react";

import { canOpen } from "../../../lib/navigation/menu";
import { ParcelDetail } from "../../parcel-detail/ParcelDetail";
import type { ParcelDetailPort } from "../../parcel-detail/port";
import { currentOrganisation } from "../../shell/model";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { booked, cancelled, claimed, inLocker, unconfirmed } from "../sampleParcels";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  booked: { label: "demo.state.booked" },
  cancelAsk: { label: "demo.state.cancelAsk" },
  returnAsk: { label: "demo.state.returnAsk" },
  comesBack: { label: "demo.state.comesBack" },
  denyAsk: { label: "demo.state.denyAsk" },
  unconfirmed: { label: "demo.state.unconfirmed" },
  claimed: { label: "demo.state.claimed" },
  edited: { label: "demo.state.edited" },
  unknown: { label: "demo.state.unknown" },
  cancelled: { label: "demo.state.cancelled" },
  notFound: { label: "demo.state.notFound" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const HOUR = 60 * 60_000;
const CAN_CANCEL: readonly State[] = ["booked", "cancelAsk", "edited", "unknown"];

function sampleFor(state: State) {
  if (CAN_CANCEL.includes(state)) return booked;
  if (state === "unconfirmed") return unconfirmed;
  if (state === "claimed") return claimed;
  if (state === "comesBack" || state === "denyAsk") {
    const askedBack = { by: "OUR_STAFF", staffReason: "SELLER_ASKED" } as const;
    return { ...inLocker, status: "RETURNING", canRequestReturn: false, askedBack } as const;
  }
  if (state === "cancelled") return cancelled;
  return state === "stale" ? { ...inLocker, asOf: DEMO_NOW - 3 * HOUR } : inLocker;
}

function sampleParcel(state: State): ParcelDetailPort {
  let parcel = sampleFor(state);
  const write = () => {
    if (state === "unknown") return Promise.reject(noAnswer());
    if (state === "edited") {
      parcel = { ...parcel, version: 2, status: "IN_TRANSIT", canCancel: false };
      return Promise.reject(refusal(409, "stale_version"));
    }
    return Promise.resolve({});
  };
  return {
    load: () =>
      state === "notFound"
        ? Promise.reject(refusal(404, "not_found"))
        : answerFor(state, parcel).then(() => parcel),
    cancel: async () => {
      await write();
      parcel = cancelled;
    },
    requestReturn: async () => {
      await write();
      parcel = { ...parcel, status: "RETURNING", canRequestReturn: false };
    },
    denyAsking: write,
    keepPlace: async () => {
      await write();
      return { keptUntil: DEMO_NOW + 24 * HOUR };
    },
  };
}

const asked: Partial<Record<State, "cancel" | "return" | "deny">> = {
  cancelAsk: "cancel",
  edited: "cancel",
  unknown: "cancel",
  returnAsk: "return",
  denyAsk: "deny",
};

function Screen({ state, session, online }: DemoScreenProps<State>) {
  const port = useMemo(() => sampleParcel(state), [state]);
  return (
    <ParcelDetail
      port={port}
      parcelId="sample"
      online={online}
      links={{
        another: "/book?like=sample",
        label: "/parcels/sample-6/label",
        problem: "/cases/new",
        payment: "/pay-on-delivery",
      }}
      canKeepPlace={canOpen("book", currentOrganisation(session).permissions)}
      promisesRefund
      canDeny
      startsAsking={asked[state] ?? null}
    />
  );
}

export const parcelDetailScreen = demoScreen({
  label: "demo.screen.A3",
  menuPage: "parcels",
  states,
  Screen,
});
