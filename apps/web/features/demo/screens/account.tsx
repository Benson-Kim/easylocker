"use client";

import { useMemo } from "react";

import { AccountView } from "../../account/AccountView";
import { PasswordForm } from "../../account/PasswordForm";
import type { Account, AccountDetails, AccountPort } from "../../account/port";
import { useAccount } from "../../account/useAccount";
import { Invitations } from "../../session/Invitations";
import type { OpenInvitation } from "../../session/port";
import { currentOrganisation, type Session } from "../../shell/model";
import { nothingHeld } from "../../shell/useShell";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { type DemoStep, useClicked, useSteps } from "../usePressed";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.accountNow" },
  whole: { label: "demo.state.accountWhole" },
  edited: { label: "demo.state.edited" },
  devicesFailed: { label: "demo.state.deviceUnknown" },
  invited: { label: "demo.state.accountInvited" },
  invitationGone: { label: "demo.state.invitationGone" },
  everywhereAsk: { label: "demo.state.everywhereAsk" },
  everywhereDrafts: { label: "demo.state.everywhereDrafts" },
  everywhereUnknown: { label: "demo.state.everywhereUnknown" },
  password: { label: "demo.state.passwordForm" },
  passwordFirst: { label: "demo.state.passwordFirst" },
  passwordWrong: { label: "demo.state.passwordWrong" },
  passwordWeak: { label: "demo.state.passwordWeak" },
  passwordForgotten: { label: "demo.state.passwordForgotten" },
  passwordProof: { label: "demo.state.passwordProof" },
  passwordUnknown: { label: "demo.state.passwordUnknown" },
  passwordSaved: { label: "demo.state.passwordSaved" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  offline: { label: "demo.state.offline", sync: "offline" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;

const grace: Account = {
  asOf: DEMO_NOW,
  version: 1,
  name: "Grace Njeri",
  phone: "+254700000401",
  email: "grace@example.com",
  hasPassword: true,
  passwordChangedAt: null,
  signedInUntil: DEMO_NOW + 5 * DAY,
};
const theirs: AccountDetails = { ...grace, version: 2, phone: "+254700000409" };

const passwordRefusals: Partial<Record<State, Parameters<typeof refusal>>> = {
  passwordWrong: [401, "sign_in_failed"],
  passwordWeak: [422, "weak_password"],
  passwordProof: [403, "proof_needed"],
};
const WHOLE: readonly State[] = ["whole", "edited", "devicesFailed"];

function samplePort(state: State): AccountPort {
  const account: Account = {
    ...grace,
    ...(state === "stale" ? { asOf: DEMO_NOW - 6 * HOUR } : {}),
    ...(state === "offline" ? { asOf: DEMO_NOW - 40 * MINUTE } : {}),
    ...(state === "passwordFirst" ? { hasPassword: false, email: null } : {}),
    ...(WHOLE.includes(state) ? { passwordChangedAt: DEMO_NOW - 82 * DAY } : {}),
  };
  const refused = passwordRefusals[state];
  return {
    read: () => answerFor(state, account),
    setPassword: () =>
      state === "passwordUnknown"
        ? Promise.reject(noAnswer())
        : refused
          ? Promise.reject(refusal(...refused))
          : Promise.resolve({}),
    signOutEverywhere: () =>
      state === "everywhereUnknown" ? Promise.reject(noAnswer()) : Promise.resolve({}),
    ...(WHOLE.includes(state)
      ? {
          details: {
            save: () =>
              state === "edited"
                ? Promise.reject(
                    refusal(409, "stale_version", {
                      clash: {
                        version: 2,
                        values: {},
                        saved_at: new Date(DEMO_NOW - 3 * MINUTE).toISOString(),
                        saved_by: null,
                      },
                    }),
                  )
                : Promise.resolve({}),
            inClash: () => theirs,
          },
          devices: {
            list: () =>
              state === "devicesFailed"
                ? Promise.reject(refusal(503, "unavailable"))
                : Promise.resolve([
                    {
                      id: "d1",
                      name: "Phone, Chrome",
                      place: "Nairobi",
                      lastUsedAt: DEMO_NOW,
                      isThisOne: true,
                    },
                    {
                      id: "d2",
                      name: "Laptop, Chrome",
                      place: null,
                      lastUsedAt: DEMO_NOW - 5 * HOUR,
                      isThisOne: false,
                    },
                    {
                      id: "d3",
                      name: "Phone, Opera Mini",
                      place: null,
                      lastUsedAt: DEMO_NOW - 12 * DAY,
                      isThisOne: false,
                    },
                  ]),
            signOut: () => Promise.resolve({}),
          },
        }
      : {}),
  };
}

const invitation: OpenInvitation = {
  id: "i1",
  organisationId: "umoja-cooperative",
  organisationName: "Umoja Cooperative",
  role: "seller_staff",
};

const both: readonly DemoStep[] = [{ current: "not my password", next: "four short words here" }];
const next: readonly DemoStep[] = [{ next: "four short words here" }];
const nothing: readonly DemoStep[] = [];
const FORGOTTEN: readonly State[] = ["passwordForgotten", "passwordProof"];
const steps: Partial<Record<State, readonly DemoStep[]>> = {
  passwordWrong: both,
  passwordWeak: both,
  passwordUnknown: both,
  passwordSaved: both,
  passwordProof: next,
};
const ASKS: readonly State[] = ["everywhereAsk", "everywhereDrafts", "everywhereUnknown"];

interface WholeProps {
  state: State;
  port: AccountPort;
  online: boolean;
  session: Session;
}

function WholeAccount({ state, port, online, session }: WholeProps) {
  const organisation = currentOrganisation(session);
  const workflow = useAccount({
    port,
    online,
    organisationName: organisation.name,
    roles: organisation.roles,
    holdings: () =>
      state === "everywhereDrafts" ? { drafts: 2, unfinished: 0, unanswered: 1 } : nothingHeld,
    onSignedOut: () => undefined,
    startsAsking: ASKS.includes(state),
  });
  const isInvited = state === "invited" || state === "invitationGone";
  return (
    <AccountView
      {...workflow}
      {...(state === "edited" ? { startsWith: { phone: "0700 000 412" } } : {})}
      invitations={
        <Invitations
          port={{
            answerInvitation: () =>
              state === "invitationGone"
                ? Promise.reject(refusal(404, "not_found"))
                : Promise.resolve({}),
          }}
          invitations={isInvited ? [invitation] : []}
          online={online}
          onAnswered={() => undefined}
        />
      }
    />
  );
}

const presses: Partial<Record<State, string>> = {
  everywhereUnknown: "[role=dialog] button.ant-btn-dangerous",
  invitationGone: "main li button.ant-btn-primary",
  edited: "main form button.ant-btn-primary",
};

function Screen({ state, session, online }: DemoScreenProps<State>) {
  const port = useMemo(() => samplePort(state), [state]);
  useSteps(steps[state] ?? nothing);
  useClicked(presses[state] ?? null);
  if (state.startsWith("password")) {
    return (
      <PasswordForm
        port={port}
        online={online}
        signInHref="/sign-in"
        signInAfterHref="/sign-in"
        startsForgotten={FORGOTTEN.includes(state)}
      />
    );
  }
  return <WholeAccount state={state} port={port} online={online} session={session} />;
}

export const accountScreen = demoScreen({
  label: "demo.screen.E4",
  menuPage: "account",
  states,
  Screen,
});
