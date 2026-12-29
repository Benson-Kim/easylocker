"use client";

import { useMemo } from "react";

import { BuyerLinkMaker } from "../../buyer-link/BuyerLink";
import type { BuyerLinkPort } from "../../buyer-link/port";
import { answerFor, never, refusal } from "../outcomes";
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
} as const;
type State = keyof typeof states;

const DAY = 24 * 60 * 60_000;

function Screen({ state, online }: DemoScreenProps<State>) {
  const port = useMemo<BuyerLinkPort>(
    () => ({
      load: () =>
        state === "notFound"
          ? Promise.reject(refusal(404, "not_found"))
          : answerFor(state, {
              asOf: DEMO_NOW,
              buyerName: booked.recipient.name,
              contents: booked.contents,
              isOver: state === "gone",
            }),
      make: () =>
        online
          ? Promise.resolve({ token: "sample-link-for-the-demo", worksUntil: DEMO_NOW + 30 * DAY })
          : never,
    }),
    [state, online],
  );
  return <BuyerLinkMaker port={port} parcelId="sample-6" online={online} />;
}

export const buyerLinkScreen = demoScreen({
  label: "demo.screen.C4link",
  menuPage: "parcels",
  states,
  Screen,
});
