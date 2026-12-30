"use client";

import { useRouter } from "next/navigation";
import { useMemo } from "react";

import { useResolveHref } from "../../../components/RouteLink";
import { pages } from "../../../lib/navigation/entries";
import { canOpen } from "../../../lib/navigation/menu";
import { Organisation } from "../../organisation/Organisation";
import type { ContactForm } from "../../organisation/model";
import { OrganisationForm } from "../../organisation/OrganisationForm";
import type {
  OrganisationDetails,
  OrganisationDocument,
  OrganisationPort,
} from "../../organisation/port";
import { currentOrganisation } from "../../shell/model";
import { NoPermission } from "../../shell/NoPermission";
import type { Till, TillPort } from "../../till/port";
import { TillForm } from "../../till/TillForm";
import { TillSection } from "../../till/TillSection";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { useAnsweredYes, usePressed } from "../usePressed";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  pending: { label: "demo.state.pending" },
  suspended: { label: "demo.state.suspended" },
  closed: { label: "demo.state.closed" },
  editDetails: { label: "demo.state.editDetails" },
  editPhone: { label: "demo.state.editPhone" },
  detailsClash: { label: "demo.state.detailsClash" },
  detailsUnknown: { label: "demo.state.detailsUnknown" },
  detailsSaved: { label: "demo.state.detailsSaved" },
  longName: { label: "demo.state.longName" },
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

const DAY = 24 * HOUR;
const documents: readonly OrganisationDocument[] = [
  { kind: "REGISTRATION", review: "ACCEPTED", endsAt: null, hasEnded: false },
  { kind: "TAX", review: "ACCEPTED", endsAt: null, hasEnded: false },
  { kind: "PERMIT", review: "ACCEPTED", endsAt: DEMO_NOW + 7 * DAY, hasEnded: false },
];

const njeri: OrganisationDetails = {
  asOf: DEMO_NOW,
  version: 3,
  stoppedBecause: null,
  documents,
  name: "Njeri Fabrics Limited",
  status: "active",
  legalType: "business",
  taxNumber: "•••••••00X",
  phone: "+254700000401",
  email: "grace@example.com",
  address: "River Road, Nairobi",
};
const variants: Partial<Record<State, Partial<OrganisationDetails>>> = {
  stale: { asOf: DEMO_NOW - 6 * HOUR },
  offline: { asOf: DEMO_NOW - 40 * MINUTE },
  pending: { status: "pending" },
  closed: { status: "closed", documents: null },
  suspended: {
    status: "suspended",
    stoppedBecause: "the business permit ended on 17 December.",
    documents: documents.map((one) =>
      one.kind === "PERMIT" ? { ...one, endsAt: DEMO_NOW - 7 * DAY, hasEnded: true } : one,
    ),
  },
  longName: {
    name: "Njeri, Wanjiku and Daughters Handmade Fabrics, Tailoring and General Merchandise Supplies (Kariobangi South) Limited",
    email: "accounts.and.deliveries.of.the.fabric.department@very-long-shop-name.example.com",
    address:
      "Shop 214, second floor, Umoja Shopping Centre, behind the old post office, River Road, next to the stage for Kariobangi South, Nairobi",
  },
};
const newerDetails: OrganisationDetails = {
  ...njeri,
  version: 4,
  phone: "+254700000409",
  email: "shop@example.com",
};

function detailsPort(state: State): OrganisationPort {
  const details = { ...njeri, ...variants[state] };
  return {
    read: () => answerFor(state, details),
    change: (change) =>
      state === "detailsUnknown"
        ? Promise.reject(noAnswer())
        : state === "detailsClash"
          ? Promise.reject(
              refusal(409, "stale_version", {
                clash: {
                  version: 4,
                  values: {},
                  saved_at: new Date(DEMO_NOW - 3 * MINUTE).toISOString(),
                  saved_by: null,
                },
              }),
            )
          : Promise.resolve({ ...details, ...change, version: details.version + 1 }),
    inClash: () => newerDetails,
    sendDocument: () => Promise.resolve({}),
  };
}

const EDITING: Partial<Record<State, Partial<ContactForm>>> = {
  editDetails: {},
  editPhone: { phone: "0700 000 412", phoneAgain: "0700 000 421" },
  detailsClash: { phone: "0700 000 412", phoneAgain: "0700 000 412" },
  detailsUnknown: { address: "Moi Avenue, Nairobi" },
};
const SENDS_DETAILS: readonly State[] = ["editPhone", "detailsClash", "detailsUnknown"];

const till: Till = {
  asOf: DEMO_NOW,
  version: 1,
  number: "000000",
  changedAt: DEMO_NOW - 20 * 24 * HOUR,
};
const noTill: Till = { ...till, version: 0, number: null, changedAt: null };
const theirs: Till = { ...till, version: 2, number: "222222", changedAt: DEMO_NOW - 3 * MINUTE };

const refusals: Partial<Record<State, Parameters<typeof refusal>>> = {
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
  const details = useMemo(() => detailsPort(state), [state]);
  const router = useRouter();
  const toOrganisation = useResolveHref()(pages.organisation.path);
  usePressed(SENDS_DETAILS.includes(state));
  useAnsweredYes(ANSWERED.includes(state));
  if (state === "noPermission" || !canOpen("organisation", organisation.permissions)) {
    return <NoPermission page="organisation" organisationName={organisation.name} goTo="parcels" />;
  }
  const startsWith = EDITING[state];
  if (startsWith) {
    return (
      <OrganisationForm
        port={details}
        organisationId="njeri-fabrics"
        online={online}
        signInHref="/sign-in"
        onDone={() => router.push(toOrganisation)}
        startsWith={startsWith}
      />
    );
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
      isJustSaved={state === "detailsSaved"}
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
