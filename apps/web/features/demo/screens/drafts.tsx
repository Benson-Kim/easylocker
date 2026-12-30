"use client";

import { useMemo, useState } from "react";

import type { Draft } from "../../booking/drafts";
import { useOutbox } from "../../booking/useOutbox";
import { Drafts } from "../../drafts/Drafts";
import { currentOrganisation } from "../../shell/model";
import { NoPermission } from "../../shell/NoPermission";
import {
  type BookOutcome,
  demoDrafts,
  demoOwner,
  sampleAttempt,
  sampleBookingPort,
  sampleDraft,
  sampleForm,
} from "../sampleBooking";
import { DEMO_NOW, SAMPLE_ERROR_REFERENCE } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  sending: { label: "demo.state.sending" },
  refused: { label: "demo.state.refused" },
  unknown: { label: "demo.state.unknown" },
  tooOld: { label: "demo.state.tooOld" },
  deleteAsk: { label: "demo.state.deleteDraftAsk" },
  empty: { label: "demo.state.empty" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offline" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const MINUTE = 60_000;
const DAY = 24 * 60 * MINUTE;

const faith = sampleDraft({
  id: "draft-1",
  form: { ...sampleForm, name: "Faith Wanjiku", toArea: "Nyeri", address: "Kamakwa Road" },
});
const ali = sampleDraft({
  id: "draft-2",
  form: { ...sampleForm, name: "Ali Hassan", toArea: "Mombasa", address: "Nyali" },
  savedAt: DEMO_NOW - 21 * MINUTE,
});
const refusal = {
  code: "location_unavailable",
  reference: SAMPLE_ERROR_REFERENCE,
} as const;

function draftsFor(state: State): readonly Draft[] {
  switch (state) {
    case "empty":
      return [];
    case "refused":
      return [{ ...faith, refusal }, ali];
    case "sending":
    case "unknown":
      return [{ ...faith, attempt: sampleAttempt(DEMO_NOW - 3 * MINUTE) }, ali];
    case "tooOld":
      return [{ ...faith, attempt: sampleAttempt(DEMO_NOW - 2 * DAY) }, ali];
    case "stale":
      return [{ ...faith, savedAt: DEMO_NOW - 8 * DAY }, ali];
    default:
      return [faith, ali];
  }
}

const outcomes: Partial<Record<State, BookOutcome>> = { sending: "sending", unknown: "noAnswer" };

function SampleDrafts({ state, online }: { state: State; online: boolean }) {
  const port = useMemo(() => sampleBookingPort(outcomes[state] ?? "booked"), [state]);
  const [store] = useState(() => demoDrafts(draftsFor(state)));
  const outbox = useOutbox({ store, book: port.book, owner: demoOwner, online });
  const shown = state === "error" ? { ...outbox, isReadable: () => false } : outbox;
  return (
    <Drafts
      port={shown}
      online={online}
      canSend
      startsAsking={state === "deleteAsk" ? faith.id : null}
    />
  );
}

function Screen({ state, session, online }: DemoScreenProps<State>) {
  if (state === "noPermission") {
    const { name } = currentOrganisation(session);
    return <NoPermission page="drafts" organisationName={name} goTo="parcels" />;
  }
  return <SampleDrafts state={state} online={online} />;
}

export const draftsScreen = demoScreen({
  label: "demo.screen.C2",
  menuPage: "drafts",
  states,
  Screen,
});
