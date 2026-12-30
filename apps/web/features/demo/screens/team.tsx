"use client";

import type { ProblemCode } from "../../../lib/api/problem";
import { useMemo } from "react";

import { canOpen } from "../../../lib/navigation/menu";
import { currentOrganisation } from "../../shell/model";
import { NoPermission } from "../../shell/NoPermission";
import type { HeldRole, SellerRole, TeamMember, TeamPort } from "../../team/port";
import { Team } from "../../team/Team";
import type { TeamOptions } from "../../team/useTeam";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { useAnsweredYes, useClicked, useDialogTyped } from "../usePressed";
import { demoScreen, type DemoScreenProps } from "./types";

const states = {
  ready: { label: "demo.state.ready" },
  empty: { label: "demo.state.empty" },
  invite: { label: "demo.state.invite" },
  inviteErrors: { label: "demo.state.inviteErrors" },
  invitedNow: { label: "demo.state.invitedNow" },
  addedNow: { label: "demo.state.addedNow" },
  alreadyHere: { label: "demo.state.alreadyHere" },
  roleAsk: { label: "demo.state.roleAsk" },
  ownRoleAsk: { label: "demo.state.ownRoleAsk" },
  edited: { label: "demo.state.edited" },
  removeAsk: { label: "demo.state.removeAsk" },
  withdrawAsk: { label: "demo.state.withdrawAsk" },
  removedNow: { label: "demo.state.removedNow" },
  onlyAdministrator: { label: "demo.state.onlyAdministrator" },
  lastAdministrator: { label: "demo.state.lastAdministrator" },
  changedMeanwhile: { label: "demo.state.changedMeanwhile" },
  signInAgain: { label: "demo.state.signInAgain" },
  unknown: { label: "demo.state.unknown" },
  longName: { label: "demo.state.longName" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const MINUTE = 60_000;
const DAY = 24 * 60 * MINUTE;
const YOU = "grace";

const held = (memberId: string, role: SellerRole, status = "active"): HeldRole => ({
  memberId,
  version: 1,
  role,
  status,
  since: DEMO_NOW - (status === "invited" ? DAY : 200 * DAY),
});
const grace: TeamMember = {
  personId: YOU,
  name: "Grace Njeri",
  phone: "+254700000401",
  roles: [held("m1", "seller_admin"), held("m2", "seller_staff")],
};
const samuel: TeamMember = {
  personId: "samuel",
  name: "Samuel Njoroge",
  phone: "+254700000409",
  roles: [held("m3", "seller_admin")],
};
const mary: TeamMember = {
  personId: "mary",
  name: "Mary Akoth",
  phone: "+254700000415",
  roles: [held("m4", "seller_staff")],
};
const daniel: TeamMember = {
  personId: "daniel",
  name: "Daniel Otieno",
  phone: "+254700000431",
  roles: [held("m5", "seller_staff", "invited")],
};
const longest: TeamMember = {
  personId: "long",
  name: "Wanjiku wa Njoroge Nyambura-Oluwaseun Achieng’ Muthoni Kariuki Wambui Atieno",
  phone: "+254700000442",
  roles: [held("m6", "seller_staff")],
};

const everyone = [daniel, mary, samuel, grace];
const teams: Partial<Record<State, readonly TeamMember[]>> = {
  empty: [grace],
  onlyAdministrator: [grace, mary],
  removedNow: [grace, samuel, daniel],
  invitedNow: everyone,
  longName: [grace, longest],
};

const refusals: Partial<Record<State, readonly [number, ProblemCode]>> = {
  alreadyHere: [409, "already_a_member"],
  lastAdministrator: [409, "last_administrator"],
  changedMeanwhile: [409, "stale_version"],
  edited: [409, "stale_version"],
  signInAgain: [403, "proof_needed"],
};

function samplePort(state: State): TeamPort {
  const answer = <Value,>(value: Value): Promise<Value> => {
    if (state === "unknown") return Promise.reject(noAnswer());
    const refused = refusals[state];
    if (!refused) return Promise.resolve(value);
    const saved_at = new Date(DEMO_NOW - 3 * MINUTE).toISOString();
    const clash = { version: 2, values: {}, saved_at, saved_by: null };
    return Promise.reject(refusal(...refused, { clash }));
  };
  return {
    list: () =>
      answerFor(state, {
        asOf: state === "stale" ? DEMO_NOW - 6 * 60 * MINUTE : DEMO_NOW,
        nextCursor: null,
        members: teams[state] ?? everyone,
      }),
    invite: ({ role }) => answer(held("m9", role, state === "addedNow" ? "active" : "invited")),
    setRole: () => answer(held("m4", "seller_admin")),
    remove: () => answer(null),
    // What is there now, for the one state where a choice is left to make.
    inClash: () => (state === "edited" ? { ...held("m4", "seller_staff"), version: 2 } : null),
  };
}

const asks: Partial<Record<State, TeamOptions["startsAsking"]>> = {
  invite: "invite",
  inviteErrors: "invite",
  invitedNow: "invite",
  addedNow: "invite",
  alreadyHere: "invite",
  signInAgain: "invite",
  roleAsk: { kind: "role", personId: "mary" },
  edited: { kind: "role", personId: "mary" },
  ownRoleAsk: { kind: "role", personId: YOU },
  lastAdministrator: { kind: "role", personId: YOU },
  removeAsk: { kind: "remove", personId: "mary" },
  removedNow: { kind: "remove", personId: "samuel" },
  changedMeanwhile: { kind: "remove", personId: "mary" },
  unknown: { kind: "remove", personId: "mary" },
  withdrawAsk: { kind: "remove", personId: "daniel" },
};

const INVITES: readonly State[] = ["invitedNow", "addedNow", "alreadyHere", "signInAgain"];
const typed = ["Peter Mwangi", "0700 000 455"];
const REMOVES: readonly State[] = ["removedNow", "changedMeanwhile", "unknown"];
const OTHER_ROLE: Partial<Record<State, SellerRole>> = {
  roleAsk: "seller_admin",
  edited: "seller_admin",
  ownRoleAsk: "seller_staff",
  lastAdministrator: "seller_staff",
};
const SAVES_ROLE: readonly State[] = ["edited", "lastAdministrator"];

function Screen({ state, session, online }: DemoScreenProps<State>) {
  const organisation = currentOrganisation(session);
  const port = useMemo(() => samplePort(state), [state]);
  const role = OTHER_ROLE[state];
  const isInviting = INVITES.includes(state);
  useDialogTyped(isInviting ? typed : null);
  useClicked(role ? `[role=dialog] input[type=radio][value=${role}]` : null);
  useAnsweredYes(state === "inviteErrors" || isInviting || SAVES_ROLE.includes(state));
  useClicked(REMOVES.includes(state) ? "[role=dialog] button.ant-btn-dangerous" : null);
  if (state === "noPermission" || !canOpen("team", organisation.permissions)) {
    return <NoPermission page="team" organisationName={organisation.name} goTo="parcels" />;
  }
  const startsAsking = asks[state];
  return (
    <Team
      port={port}
      online={online}
      personId={YOU}
      organisationName={organisation.name}
      canManage={organisation.permissions.includes("users.manage")}
      signInHref="/sign-in"
      onOwnRoleChanged={() => undefined}
      {...(startsAsking ? { startsAsking } : {})}
    />
  );
}

export const teamScreen = demoScreen({
  label: "demo.screen.E2",
  menuPage: "team",
  states,
  Screen,
});
