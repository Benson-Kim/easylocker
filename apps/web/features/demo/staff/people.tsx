"use client";

import "../../../lib/i18n/people";

import { useMemo, useState } from "react";

import { AddPerson } from "../../people/AddPerson";
import { ChangeRole } from "../../people/ChangeRole";
import { PeopleList } from "../../people/PeopleList";
import { PersonPage } from "../../people/PersonPage";
import type {
  Around,
  HeldRole,
  PeopleFilter,
  PeoplePort,
  Person,
  PersonDetails,
  Role,
  Step,
} from "../../people/port";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "../screens/types";
import { COLLEAGUE, decisionIn, type DemoAct, ME, StaffDemo, useActs } from "./StaffDemo";
import { DAY, demoId, HOUR } from "./story";

const role = (id: string, name: Role, change: Partial<HeldRole> = {}): HeldRole => ({
  id: demoId(id),
  version: 1,
  role: name,
  isActive: true,
  since: DEMO_NOW - 80 * DAY,
  endsAt: null,
  ...change,
});
const person = (
  id: string,
  name: string,
  roles: HeldRole[],
  change: Partial<Person> = {},
): Person => ({
  id: demoId(id),
  name,
  phone: "+254700000431",
  roles,
  lastSignInAt: DEMO_NOW - 3 * HOUR,
  ...change,
});
const you = person("b1000000", "Naomi Chepkemoi", [role("b2000000", "system_admin")], { id: ME });
const paul = person("b1000001", "Paul Gitonga", [role("b2000001", "system_admin")], {
  id: COLLEAGUE,
});
const amina = person("b1000002", "Amina Juma", [role("b2000002", "support")]);
const otherAmina = person("b1000007", "Amina Juma", [role("b2000009", "finance")], {
  phone: "+254711990977",
});
const daniel = person("b1000003", "Daniel Kiplagat", [
  role("b2000003", "support"),
  role("b2000004", "finance"),
]);
const peter = person(
  "b1000004",
  "Peter Kiprono",
  [role("b2000005", "maintenance", { isActive: false, endsAt: null, since: DEMO_NOW - HOUR })],
  { lastSignInAt: null },
);
const ruth = person("b1000005", "Ruth Wambui", [role("b2000006", "operations")]);
const john = person("b1000006", "John Mwangi", [
  role("b2000007", "system_admin"),
  role("b2000008", "operations"),
]);
const grace = person("b1000008", "Grace Njeri", [], { lastSignInAt: DEMO_NOW - 40 * DAY });
const team = [you, paul, amina, otherAmina, daniel, peter, ruth];

const yours = { id: ME, name: you.name, isAdministrator: true };
const pauls = { id: COLLEAGUE, name: paul.name, isAdministrator: true };
const ruths = { id: ruth.id, name: ruth.name, isAdministrator: false };
const around: Around = {
  asOf: DEMO_NOW,
  approvers: [yours, pauls, ruths],
  isFirst: false,
  businesses: {},
  unagreed: [],
};
const first: Around = { ...around, approvers: [yours], isFirst: true };
const inBusiness: Around = {
  ...around,
  businesses: {
    [ruth.id]: [
      {
        id: demoId("b3000001"),
        name: "Njeri Fabrics",
        roles: ["seller_admin"],
        hasAdministrator: true,
        isOnlyAdministrator: true,
      },
    ],
  },
};
const emergency: Around = {
  ...around,
  unagreed: [{ requestId: demoId("a9900023"), roleId: demoId("b2000001"), how: "emergency" }],
};

const step = (id: string, action: string, change: Partial<Step> = {}): Step => ({
  id: demoId(id),
  at: DEMO_NOW - 80 * DAY,
  action,
  role: "support",
  reason: null,
  byId: COLLEAGUE,
  byName: paul.name,
  ...change,
});
const steps = [
  step("b4000002", "member.invitation_accepted", { byId: amina.id, byName: amina.name }),
  step("b4000001", "member.invited", { reason: "The desk in Nakuru needs a second person." }),
];
const nothing: PeoplePort = {
  ask: () => Promise.reject(noAnswer()),
  around: () => Promise.resolve(around),
  list: () => Promise.reject(noAnswer()),
  person: () => Promise.reject(noAnswer()),
  endRole: () => Promise.reject(noAnswer()),
};
const noActs: readonly DemoAct[] = [];

const listStates = {
  ready: { label: "demo.state.ready" },
  oneAdmin: { label: "demo.staff.oneAdmin" },
  bothList: { label: "demo.staff.bothList" },
  emergencyList: { label: "demo.staff.emergencyList" },
  bothUnread: { label: "demo.staff.bothUnread" },
  leftList: { label: "demo.staff.leftList" },
  noMatch: { label: "demo.staff.noMatch" },
  manyPages: { label: "demo.staff.manyPages" },
  readOnly: { label: "demo.staff.readOnly" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type ListState = keyof typeof listStates;

const lists: Partial<Record<ListState, readonly Person[]>> = {
  oneAdmin: [you],
  bothList: [...team, john],
  leftList: [grace],
  noMatch: [],
};
const arounds: Partial<Record<ListState, Around>> = {
  oneAdmin: first,
  bothList: inBusiness,
  emergencyList: emergency,
  bothUnread: { ...around, businesses: null },
};

function ListScreen(props: DemoScreenProps<ListState>) {
  const { state } = props;
  const [filter, setFilter] = useState<Omit<PeopleFilter, "search">>({
    view: state === "leftList" ? "left" : "here",
    role: null,
  });
  const port = useMemo<PeoplePort>(
    () => ({
      ...nothing,
      around: () => Promise.resolve(arounds[state] ?? around),
      list: () =>
        answerFor(state, null).then(() => ({
          asOf: state === "stale" ? DEMO_NOW - 3 * HOUR : DEMO_NOW,
          people: lists[state] ?? team,
          nextCursor: state === "manyPages" ? "next" : null,
        })),
    }),
    [state],
  );
  return (
    <StaffDemo {...props} without={state === "readOnly" ? ["staff.manage"] : []}>
      <PeopleList port={port} filter={filter} onFilter={setFilter} />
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
  personWaiting: { label: "demo.staff.personWaiting" },
  personBoth: { label: "demo.staff.personBoth" },
  personBothRoles: { label: "demo.staff.personBothRoles" },
  personEmergency: { label: "demo.staff.personEmergency" },
  personLeft: { label: "demo.staff.personLeft" },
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

const details = (one: Person, change: Partial<PersonDetails> = {}): PersonDetails => ({
  asOf: DEMO_NOW,
  version: 1,
  person: one,
  around,
  history: { steps, hasMore: false },
  waiting: null,
  ...change,
});
const invitedOnly = [step("b4000003", "member.invited", { role: "maintenance" })];
const removedLast = [step("b4000004", "member.removed", { reason: "Last day was Friday." })];
const shown: Partial<Record<OneState, PersonDetails>> = {
  personTwoRoles: details(daniel),
  takeRoleAsk: details(daniel),
  personInvited: details(peter, { history: { steps: invitedOnly, hasMore: false } }),
  personWaiting: details(amina, {
    waiting: { id: demoId("a9900022"), role: "operations", byName: paul.name },
  }),
  personBoth: details(ruth, { around: inBusiness }),
  personBothRoles: details(john),
  personEmergency: details(paul, { around: emergency }),
  personLeft: details(grace, { history: { steps: [...removedLast, ...steps], hasMore: false } }),
  personOwn: details(you),
  personOwnAlone: details(you, { around: first }),
  personLastAdmin: details(paul, { around: { ...around, approvers: [pauls, ruths] } }),
  removeLastButOne: details(paul),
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
  const port = useMemo<PeoplePort>(() => {
    let now = shown[state] ?? details(amina);
    const asOf = state === "stale" ? DEMO_NOW - 3 * HOUR : DEMO_NOW;
    return {
      ...nothing,
      person: () =>
        state === "notThere"
          ? Promise.reject(refusal(404, "not_found"))
          : answerFor(state, null).then(() => ({ ...now, asOf })),
      endRole: async ({ roleId }) => {
        await decisionIn(state);
        const roles = now.person.roles.filter(({ id }) => id !== roleId);
        now = { ...now, version: 2, person: { ...now.person, roles } };
      },
    };
  }, [state]);
  useActs(acts[state] ?? noActs);
  return (
    <StaffDemo {...props} without={state === "readOnly" ? ["staff.manage"] : []}>
      <PersonPage port={port} personId={(shown[state] ?? details(amina)).person.id} />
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

const askStates = {
  addEmpty: { label: "demo.staff.addEmpty" },
  addWrong: { label: "demo.staff.addWrong" },
  addAsk: { label: "demo.staff.addAsk" },
  addOneOther: { label: "demo.staff.addOneOther" },
  addNobody: { label: "demo.staff.addNobody" },
  addAlone: { label: "demo.staff.addAlone" },
  addAloneAsk: { label: "demo.staff.addAloneAsk" },
  changeRole: { label: "demo.staff.changeRole" },
  changeRoleAsk: { label: "demo.staff.changeRoleAsk" },
  changeOwn: { label: "demo.staff.changeOwn" },
  keptApart: { label: "demo.staff.keptApart" },
  signInAgain: { label: "demo.staff.signInAgain" },
  answerLost: { label: "demo.staff.answerLost" },
  readOnly: { label: "demo.staff.readOnly" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
} as const;
type AskState = keyof typeof askStates;

const typed: readonly DemoAct[] = [
  { fill: "ask.name", with: "Peter Kiprono" },
  { fill: "ask.phone", with: "0700 000 455" },
];
const save: DemoAct = { press: "staff.save" };
const adding: readonly DemoAct[] = [
  ...typed,
  { choose: "role.maintenance" },
  { write: "Starts on Monday. Repairs the lockers in Nakuru." },
  save,
];
const moving: readonly DemoAct[] = [
  { choose: "role.operations" },
  { write: "Moves to the operations team." },
];
const alone: readonly DemoAct[] = [...typed, { choose: "role.operations" }];
const askActs: Partial<Record<AskState, readonly DemoAct[]>> = {
  addWrong: [save],
  addAsk: adding,
  addOneOther: [...typed, { choose: "role.maintenance" }],
  addAlone: alone,
  addAloneAsk: [...alone, { write: "We start the service together." }, save],
  changeRole: moving,
  changeRoleAsk: [...moving, save],
  signInAgain: [...adding, { press: "setting.ask" }],
  answerLost: [...adding, { press: "setting.ask" }],
};
const askArounds: Partial<Record<AskState, Around>> = {
  addAlone: first,
  addAloneAsk: first,
  addOneOther: { ...around, approvers: [yours, pauls] },
  addNobody: { ...first, isFirst: false },
};
const changing: Partial<Record<AskState, { one: Person; instead: string | null }>> = {
  changeRole: { one: amina, instead: demoId("b2000002") },
  changeRoleAsk: { one: amina, instead: demoId("b2000002") },
  changeOwn: { one: you, instead: demoId("b2000000") },
  keptApart: { one: paul, instead: null },
};
const stay = () => undefined;

function AskScreen(props: DemoScreenProps<AskState>) {
  const { state } = props;
  const change = changing[state];
  const port = useMemo<PeoplePort>(
    () => ({
      ...nothing,
      around: () => answerFor(state, null).then(() => askArounds[state] ?? around),
      person: () => Promise.resolve(details(changing[state]?.one ?? amina)),
      ask: () => decisionIn(state).then(() => ({ requestId: null })),
    }),
    [state],
  );
  useActs(askActs[state] ?? noActs);
  return (
    <StaffDemo {...props} without={state === "readOnly" ? ["staff.manage"] : []}>
      {change ? (
        <ChangeRole
          port={port}
          personId={change.one.id}
          insteadId={change.instead}
          onAsked={stay}
        />
      ) : (
        <AddPerson port={port} onAsked={stay} />
      )}
    </StaffDemo>
  );
}

export const askRoleScreen = demoScreen({
  label: "demo.screen.askRole",
  menuPage: "users",
  person: "admin",
  states: askStates,
  Screen: AskScreen,
});
