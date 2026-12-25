"use client";

import { useMemo } from "react";

import { Notifications } from "../../notifications/Notifications";
import type {
  NotificationPage,
  NotificationsPort,
  SellerNotification,
} from "../../notifications/port";
import { answerFor, noAnswer } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { kes } from "../sampleParcels";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  unknown: { label: "demo.state.markUnknown" },
  loading: { label: "demo.state.loading" },
  empty: { label: "demo.state.empty" },
  error: { label: "demo.state.error" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;

const claimed: SellerNotification = {
  id: "n1",
  kind: "PAYMENT_CLAIMED",
  at: DEMO_NOW - 10 * MINUTE,
  isRead: false,
  parcelId: "sample-4",
  trackingNumber: "4820552819063",
  recipientName: "Peter Kiprono",
  place: null,
  amount: kes(3_500),
  pickupDeadline: null,
};
const notifications: readonly SellerNotification[] = [
  claimed,
  {
    ...claimed,
    id: "n2",
    kind: "IN_LOCKER",
    at: DEMO_NOW - 4 * HOUR,
    parcelId: "sample-1",
    trackingNumber: "4821709355128",
    recipientName: "Achieng Odhiambo",
    place: "Kisumu Mega Plaza",
    amount: null,
    pickupDeadline: Date.parse("2026-12-27T18:00:00+03:00"),
  },
  {
    ...claimed,
    id: "n3",
    kind: "OUT_FOR_DELIVERY",
    at: DEMO_NOW - 6 * HOUR,
    isRead: true,
    parcelId: "sample-2",
    trackingNumber: "4821664020874",
    recipientName: "Brian Mutua",
    amount: null,
  },
  {
    ...claimed,
    id: "n4",
    kind: "RETURNING",
    at: DEMO_NOW - 21 * HOUR,
    isRead: true,
    parcelId: "sample-5",
    trackingNumber: "4819883417256",
    recipientName: "Mercy Chebet",
    amount: null,
  },
];

function samplePort(state: State): NotificationsPort {
  let isRead = false;
  const page = (): NotificationPage => ({
    asOf: state === "stale" ? DEMO_NOW - 6 * HOUR : DEMO_NOW,
    notifications:
      state === "empty"
        ? []
        : notifications.map((one) => ({ ...one, isRead: isRead || one.isRead })),
    unread: isRead || state === "empty" ? 0 : 2,
    nextCursor: null,
  });
  return {
    load: () => answerFor(state, page()),
    markAllRead: () => {
      if (state === "unknown") return Promise.reject(noAnswer());
      isRead = true;
      return Promise.resolve({});
    },
  };
}

function Screen({ state, online }: DemoScreenProps<State>) {
  const port = useMemo(() => samplePort(state), [state]);
  return <Notifications port={port} online={online} />;
}

export const notificationsScreen = demoScreen({
  label: "demo.screen.C7",
  menuPage: "notifications",
  states,
  Screen,
});
