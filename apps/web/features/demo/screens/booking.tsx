"use client";

import { useMemo, useState } from "react";

import { Booking, BookingNotAllowed } from "../../booking/Booking";
import type { Draft } from "../../booking/drafts";
import { emptyForm, type Step } from "../../booking/model";
import { UnfinishedQuestion } from "../../booking/UnfinishedQuestion";
import { useOutbox } from "../../booking/useOutbox";
import { currentOrganisation } from "../../shell/model";
import { NoPermission } from "../../shell/NoPermission";
import {
  type BookOutcome,
  demoDrafts,
  demoOwner,
  sampleBookingPort,
  sampleDraft,
  sampleForm,
} from "../sampleBooking";
import { usePressed } from "../usePressed";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  empty: { label: "demo.state.empty" },
  fieldErrors: { label: "demo.state.fieldErrors" },
  tooBig: { label: "demo.state.tooBig" },
  error: { label: "demo.state.error" },
  review: { label: "demo.state.review" },
  priceChanged: { label: "demo.state.priceChanged" },
  mustPrepay: { label: "demo.state.mustPrepay" },
  result: { label: "demo.state.result" },
  unknown: { label: "demo.state.unknown" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  noPayOnDelivery: { label: "demo.state.noPayOnDelivery" },
  unfinished: { label: "demo.state.unfinished" },
  draftSaved: { label: "demo.state.draftSaved", sync: "offlineEmpty" },
  notActive: { label: "demo.state.notActive" },
  noPermission: { label: "demo.state.noPermission" },
} as const;
type State = keyof typeof states;

interface Setting {
  startsAt?: Step;
  outcome?: BookOutcome;
  isPressed?: boolean;
  form?: Draft["form"];
}

const settings: Partial<Record<State, Setting>> = {
  empty: { form: emptyForm },
  fieldErrors: {
    startsAt: "parcel",
    isPressed: true,
    form: { ...sampleForm, weightBand: null, contents: "", acceptsRule: false },
  },
  tooBig: { startsAt: "destination", form: { ...sampleForm, kind: "LOCKER" } },
  error: { startsAt: "service" },
  noPayOnDelivery: { startsAt: "destination" },
  review: { startsAt: "review" },
  priceChanged: { startsAt: "review", outcome: "priceChanged", isPressed: true },
  mustPrepay: { startsAt: "review", outcome: "mustPrepay", isPressed: true },
  result: { startsAt: "review", isPressed: true },
  unknown: { startsAt: "review", outcome: "noAnswer", isPressed: true },
  offline: { startsAt: "review" },
  draftSaved: { startsAt: "review", isPressed: true },
};

const collectionArea = { read: () => "", write: () => undefined };
const nothing = () => undefined;

function Form({ state, online }: { state: State; online: boolean }) {
  const setting = settings[state] ?? {};
  const { startsAt = "recipient", outcome = "booked", isPressed = false, form } = setting;
  const port = useMemo(() => sampleBookingPort(outcome, state !== "error"), [outcome, state]);
  const [store] = useState(() => demoDrafts([]));
  const outbox = useOutbox({ store, book: port.book, owner: demoOwner, online });
  const [round, setRound] = useState(0);
  usePressed(isPressed);
  return (
    <Booking
      key={round}
      port={port}
      outbox={outbox}
      online={online}
      initial={round === 0 ? sampleDraft({ form: form ?? sampleForm }) : null}
      startsAt={round === 0 ? startsAt : "recipient"}
      takesFocus={round > 0}
      collectionArea={collectionArea}
      offersPayOnDelivery={state !== "noPayOnDelivery"}
      onSessionLost={nothing}
      access={{ canPick: true, canSave: true, canSetCollection: true }}
      labelHref={() => "/parcels/sample-6/label"}
      onAnother={() => setRound((count) => count + 1)}
      onDiscarded={() => setRound((count) => count + 1)}
    />
  );
}

/** Asks first, and then goes on with the form that was left. */
function Unfinished({ online }: { online: boolean }) {
  const [next, setNext] = useState<State | null>(null);
  if (next) return <Form state={next} online={online} />;
  const draft = sampleDraft();
  const unfinished = { draft, step: "destination", changedAt: draft.savedAt } as const;
  const otherwise = { kind: "open", draft: null, step: "recipient" } as const;
  return (
    <UnfinishedQuestion
      question={{ kind: "ask", unfinished, isStoredToo: false, otherwise }}
      onGoOn={() => setNext("ready")}
      onGiveUp={() => setNext("empty")}
    />
  );
}

function Screen({ state, session, online }: DemoScreenProps<State>) {
  if (state === "notActive") return <BookingNotAllowed status="pending" />;
  if (state === "noPermission") {
    const { name } = currentOrganisation(session);
    return <NoPermission page="book" organisationName={name} goTo="parcels" />;
  }
  if (state === "unfinished") return <Unfinished online={online} />;
  return <Form state={state} online={online} />;
}

export const bookingScreen = demoScreen({
  label: "demo.screen.A4",
  menuPage: "book",
  states,
  Screen,
});
