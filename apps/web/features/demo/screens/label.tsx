"use client";

import { useMemo } from "react";

import { Label } from "../../label/Label";
import type { LabelParcel, LabelPort } from "../../label/port";
import { answerFor, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { booked } from "../sampleParcels";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  gone: { label: "demo.state.gone" },
  notFound: { label: "demo.state.notFound" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  unreachable: { label: "demo.state.unreachable", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const DAY = 24 * 60 * 60_000;
const parcel: LabelParcel = {
  asOf: DEMO_NOW,
  trackingNumber: booked.trackingNumber,
  recipientName: booked.recipient.name,
  destination: { kind: "LOCKER", words: "Nairobi CBD, Nairobi" },
  size: booked.size,
  isWithSeller: true,
};

function Screen({ state, online }: DemoScreenProps<State>) {
  const port = useMemo<LabelPort>(() => {
    const asOf = state === "stale" ? DEMO_NOW - 2 * DAY : DEMO_NOW;
    return {
      load: () =>
        state === "notFound"
          ? Promise.reject(refusal(404, "not_found"))
          : answerFor(state, { ...parcel, asOf, isWithSeller: state !== "gone" }),
    };
  }, [state]);
  return <Label port={port} parcelId="sample-6" online={online} />;
}

export const labelScreen = demoScreen({
  label: "demo.screen.C4",
  menuPage: "parcels",
  states,
  Screen,
});
