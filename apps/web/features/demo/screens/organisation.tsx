"use client";

import { useMemo } from "react";

import { pages } from "../../../lib/navigation/entries";
import { canOpen } from "../../../lib/navigation/menu";
import { Organisation } from "../../organisation/Organisation";
import type { OrganisationDetails, OrganisationPort } from "../../organisation/port";
import { currentOrganisation } from "../../shell/model";
import { NoPermission } from "../../shell/NoPermission";
import type { Till, TillPort } from "../../till/port";
import { TillForm } from "../../till/TillForm";
import { TillSection } from "../../till/TillSection";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { useAnsweredYes } from "../usePressed";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  noTill: { label: "demo.state.noTill" },
  setTill: { label: "demo.state.setTill" },
  changeTill: { label: "demo.state.changeTill" },
  tillAsk: { label: "demo.state.tillAsk" },
  notATill: { label: "demo.state.notATill" },
  signInAgain: { label: "demo.state.signInAgain" },
  edited: { label: "demo.state.edited" },
  unknown: { label: "demo.state.unknown" },
  saved: { label: "demo.state.tillSaved" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;

const njeri: OrganisationDetails = {
  asOf: DEMO_NOW,
  name: "Njeri Fabrics Limited",
  status: "active",
  legalType: "business",
  taxNumber: "•••••••00X",
  phone: "+254700000401",
  email: "grace@example.com",
  address: "River Road, Nairobi",
};
const till: Till = {
  asOf: DEMO_NOW,
  version: 1,
  number: "000000",
  changedAt: DEMO_NOW - 20 * 24 * HOUR,
};
const noTill: Till = { ...till, version: 0, number: null, changedAt: null };
const theirs: Till = { ...till, version: 2, number: "222222", changedAt: DEMO_NOW - 3 * MINUTE };

const refusals: Partial<Record<State, readonly [number, string]>> = {
  notATill: [422, "invalid_till"],
  signInAgain: [403, "proof_needed"],
  edited: [409, "stale_version"],
};

function samplePort(state: State): TillPort {
  return {
    read: () => Promise.resolve(state === "noTill" || state === "setTill" ? noTill : till),
    set: ({ version, number }) => {
      if (state === "unknown") return Promise.reject(noAnswer());
      const refused = refusals[state];
      return refused
        ? Promise.reject(refusal(...refused))
        : Promise.resolve({ ...till, version: version + 1, number, changedAt: DEMO_NOW });
    },
    inClash: () => theirs,
  };
}

const FORMS: readonly State[] = [
  "setTill",
  "changeTill",
  "tillAsk",
  "notATill",
  "signInAgain",
  "edited",
  "unknown",
  "saved",
];
const ASKING: readonly State[] = FORMS.slice(2);
const ANSWERED: readonly State[] = FORMS.slice(3);

function Screen({ state, session, online }: DemoScreenProps<State>) {
  const organisation = currentOrganisation(session);
  const port = useMemo(() => samplePort(state), [state]);
  const details = useMemo<OrganisationPort>(
    () => ({
      read: () =>
        answerFor(state, state === "stale" ? { ...njeri, asOf: DEMO_NOW - 3 * HOUR } : njeri),
    }),
    [state],
  );
  useAnsweredYes(ANSWERED.includes(state));
  if (state === "noPermission" || !canOpen("organisation", organisation.permissions)) {
    return <NoPermission page="organisation" organisationName={organisation.name} goTo="parcels" />;
  }
  if (FORMS.includes(state)) {
    const isAsking = ASKING.includes(state);
    return (
      <TillForm
        port={port}
        online={online}
        organisationName={organisation.name}
        signInHref="/sign-in"
        bookHref={pages.book.path}
        startsWith={state === "notATill" ? "0123" : isAsking ? "111111" : ""}
        startsAsking={isAsking}
      />
    );
  }
  return (
    <Organisation
      port={details}
      organisationId="njeri-fabrics"
      online={online}
      till={<TillSection port={port} />}
    />
  );
}

export const organisationScreen = demoScreen({
  label: "demo.screen.E1",
  menuPage: "organisation",
  states,
  Screen,
});
