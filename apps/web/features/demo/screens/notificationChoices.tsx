"use client";

import { useMemo } from "react";

import { NotificationChoices } from "../../notification-choices/NotificationChoices";
import type {
  Choices,
  NotificationChoices as Saved,
  NotificationChoicesPort,
} from "../../notification-choices/port";
import { currentOrganisation } from "../../shell/model";
import { NoPermission } from "../../shell/NoPermission";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { usePressed } from "../usePressed";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  claimedOff: { label: "demo.state.claimedOff" },
  noEmail: { label: "demo.state.noEmail" },
  edited: { label: "demo.state.edited" },
  unknown: { label: "demo.state.unknown" },
  saved: { label: "demo.state.choicesSaved" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const MINUTE = 60_000;
const both = { sms: true, email: true };
const emailOnly = { sms: false, email: true };
const choices: Choices = {
  PAYMENT_CLAIMED: both,
  DELIVERED: emailOnly,
  RETURNING: both,
  WAITING_LONG: { sms: true, email: false },
  CASE_CHANGED: emailOnly,
  BALANCE_LOW: both,
};
const saved: Saved = {
  asOf: DEMO_NOW,
  version: 1,
  choices,
  phone: "+254700000401",
  email: "grace@example.com",
};

function samplePort(state: State): NotificationChoicesPort {
  const now: Saved = {
    ...saved,
    ...(state === "stale" ? { asOf: DEMO_NOW - 360 * MINUTE } : {}),
    ...(state === "noEmail" ? { email: null } : {}),
  };
  return {
    read: () => answerFor(state, now),
    save: ({ choices: chosen }) => {
      if (state === "unknown") return Promise.reject(noAnswer());
      if (state !== "edited") return Promise.resolve({ ...now, version: 2, choices: chosen });
      const saved_at = new Date(DEMO_NOW - 3 * MINUTE).toISOString();
      const clash = { version: 2, values: {}, saved_at, saved_by: null };
      return Promise.reject(refusal(409, "stale_version", { clash }));
    },
    inClash: () => ({
      ...now,
      version: 2,
      choices: { ...choices, DELIVERED: { sms: false, email: false } },
    }),
  };
}

const withSms = (before: Choices): Choices => ({ ...before, DELIVERED: both });
const withoutClaims = (before: Choices): Choices => ({ ...before, PAYMENT_CLAIMED: emailOnly });
const SAVES: readonly State[] = ["edited", "unknown", "saved"];

function Screen({ state, session, online }: DemoScreenProps<State>) {
  const port = useMemo(() => samplePort(state), [state]);
  usePressed(SAVES.includes(state));
  if (state === "noPermission") {
    const { name } = currentOrganisation(session);
    return <NoPermission page="notifications" organisationName={name} goTo="parcels" />;
  }
  const startsWith =
    state === "claimedOff" ? withoutClaims : SAVES.includes(state) ? withSms : undefined;
  return (
    <NotificationChoices port={port} online={online} {...(startsWith ? { startsWith } : {})} />
  );
}

export const notificationChoicesScreen = demoScreen({
  label: "demo.screen.E3",
  menuPage: "notifications",
  states,
  Screen,
});
