"use client";

import "../../../lib/i18n/people";

import { useMemo } from "react";

import { PeopleList } from "../../people/PeopleList";
import { PersonPage } from "../../people/PersonPage";
import type { HeldRole, People, PeoplePort, Person } from "../../people/port";
import { answerFor, noAnswer } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "../screens/types";
import { decisionIn, type DemoAct, ME, StaffDemo, useActs } from "./StaffDemo";
import { DAY, demoId, HOUR } from "./story";

const role = (id: string, name: string, change: Partial<HeldRole> = {}): HeldRole => ({
  id: demoId(id),
  version: 1,
  role: name,
  isActive: true,
  addedAt: DEMO_NOW - 80 * DAY,
  ...change,
});
const person = (id: string, name: string, roles: HeldRole[]): Person => ({
  id: demoId(id),
  name,
  phone: "+254700000431",
  roles,
  businesses: [],
});
const you: Person = {
  ...person("b1000000", "Naomi Chepkemoi", [role("b2000000", "system_admin")]),
  id: ME,
};
const paul = person("b1000001", "Paul Gitonga", [role("b2000001", "system_admin")]);
const amina = person("b1000002", "Amina Juma", [role("b2000002", "support")]);
const daniel = person("b1000003", "Daniel Kiplagat", [
  role("b2000003", "support"),
  role("b2000004", "finance"),
]);
const peter = person("b1000004", "Peter Kiprono", [
  role("b2000005", "maintenance", { isActive: false, addedAt: DEMO_NOW - HOUR }),
]);
const ruth: Person = {
  ...person("b1000005", "Ruth Wambui", [role("b2000006", "operations")]),
  businesses: [{ id: demoId("b3000001"), name: "Njeri Fabrics", roles: ["seller_admin"] }],
};
const john = person("b1000006", "John Mwangi", [role("b2000007", "operations")]);
const team = [you, paul, amina, daniel, peter, john];

const all = (people: readonly Person[], change: Partial<People> = {}): People => ({
  asOf: DEMO_NOW,
  version: 1,
  people,
  isWhole: true,
  areBusinessesRead: true,
  ...change,
});

const listStates = {
  ready: { label: "demo.state.ready" },
  oneAdmin: { label: "demo.staff.oneAdmin" },
  bothList: { label: "demo.staff.bothList" },
  bothUnread: { label: "demo.staff.bothUnread" },
  noMatch: { label: "demo.staff.noMatch" },
  readOnly: { label: "demo.staff.readOnly" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type ListState = keyof typeof listStates;

const lists: Partial<Record<ListState, People>> = {
  oneAdmin: all([you]),
  bothList: all([...team, ruth]),
  bothUnread: all(team, { areBusinessesRead: false }),
};
const noActs: readonly DemoAct[] = [];
const searching: readonly DemoAct[] = [{ fill: "people.find", with: "xyz" }];

function ListScreen(props: DemoScreenProps<ListState>) {
  const { state } = props;
  const port = useMemo<PeoplePort>(
    () => ({
      load: () => answerFor(state, null).then(() => lists[state] ?? all(team)),
      endRole: () => Promise.reject(noAnswer()),
    }),
    [state],
  );
  useActs(state === "noMatch" ? searching : noActs);
  return (
    <StaffDemo {...props} without={state === "readOnly" ? ["staff.manage"] : []}>
      <PeopleList port={port} />
    </StaffDemo>
  );
}

export const peopleScreen = demoScreen({
  label: "demo.screen.people",
  menuPage: "users",
  person: "admin",
  states: listStates,
  Screen: ListScreen,
});

const oneStates = {
  personOne: { label: "demo.staff.personOne" },
  personTwoRoles: { label: "demo.staff.personTwoRoles" },
  personInvited: { label: "demo.staff.personInvited" },
  personBoth: { label: "demo.staff.personBoth" },
  personOwn: { label: "demo.staff.personOwn" },
  personOwnAlone: { label: "demo.staff.personOwnAlone" },
  personLastAdmin: { label: "demo.staff.personLastAdmin" },
  removeAsk: { label: "demo.staff.removeAsk" },
  removeLastButOne: { label: "demo.staff.removeLastButOne" },
  takeRoleAsk: { label: "demo.staff.takeRoleAsk" },
  removeDone: { label: "demo.staff.removeDone" },
  signInAgain: { label: "demo.staff.signInAgain" },
  answerLost: { label: "demo.staff.answerLost" },
  lostSame: { label: "demo.staff.lostSame" },
  readOnly: { label: "demo.staff.readOnly" },
  notThere: { label: "demo.staff.notThere" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type OneState = keyof typeof oneStates;

const shown: Partial<Record<OneState, readonly [Person, People]>> = {
  personTwoRoles: [daniel, all(team)],
  takeRoleAsk: [daniel, all(team)],
  personInvited: [peter, all(team)],
  personBoth: [ruth, all([...team, ruth])],
  personOwn: [you, all(team)],
  personOwnAlone: [you, all([you, amina])],
  personLastAdmin: [paul, all([paul, amina])],
  removeLastButOne: [paul, all(team)],
  notThere: [ruth, all(team)],
};
const removing: readonly DemoAct[] = [
  { press: "person.remove" },
  { write: "Last day was Friday. The phone and the badge are back." },
];
const removed: readonly DemoAct[] = [...removing, { press: "person.remove" }];
const acts: Partial<Record<OneState, readonly DemoAct[]>> = {
  removeAsk: removing,
  removeLastButOne: [{ press: "person.remove" }],
  takeRoleAsk: [{ press: "person.takeRole" }],
  removeDone: removed,
  signInAgain: removed,
  answerLost: removed,
  lostSame: [...removed, { press: "staff.lost.look" }],
};

function OneScreen(props: DemoScreenProps<OneState>) {
  const { state } = props;
  const [who, people] = shown[state] ?? [amina, all(team)];
  const port = useMemo<PeoplePort>(() => {
    let now = people;
    return {
      load: () => answerFor(state, null).then(() => now),
      endRole: async ({ roleId }) => {
        await decisionIn(state);
        const left = now.people.map((one) => ({
          ...one,
          roles: one.roles.filter(({ id }) => id !== roleId),
        }));
        now = { ...now, people: left.filter(({ roles }) => roles.length > 0) };
      },
    };
  }, [state, people]);
  useActs(acts[state] ?? noActs);
  return (
    <StaffDemo {...props} without={state === "readOnly" ? ["staff.manage"] : []}>
      <PersonPage port={port} personId={who.id} />
    </StaffDemo>
  );
}

export const personScreen = demoScreen({
  label: "demo.screen.person",
  menuPage: "users",
  person: "admin",
  states: oneStates,
  Screen: OneScreen,
});
