"use client";

import "../../../lib/i18n/people";

import { useMemo, useState } from "react";

import { ApprovalList } from "../../approvals/ApprovalList";
import { ApprovalPage } from "../../approvals/ApprovalPage";
import {
  type ApprovalsPort,
  type Evidence,
  type Request,
  REQUEST_GROUPS,
  type RequestDetails,
  type RequestFilter,
  type RequestGroup,
} from "../../approvals/port";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "../screens/types";
import { COLLEAGUE, decisionIn, type DemoAct, ME, StaffDemo, useActs } from "./StaffDemo";
import { CODE_ID, DAY, demoId, HOUR, MINUTE, parcel, PARCEL_ID, story } from "./story";

const base: Request = {
  id: demoId("a9900001"),
  version: 1,
  about: "extra_code",
  subjectId: CODE_ID,
  subjectName: null,
  reason:
    "Parcel 6923 2321 24075. Two messages were mixed up. Called back on the number of the booking.",
  status: "open",
  role: null,
  askedBy: COLLEAGUE,
  askedByName: "Paul Gitonga",
  answeredByName: null,
  askedAt: DEMO_NOW - 12 * MINUTE,
  endsAt: DEMO_NOW + 3 * DAY,
  answeredBy: null,
  answeredAt: null,
  usedAt: null,
  stillApplies: true,
  missing: [],
};
const goods: Request = {
  ...base,
  id: demoId("a9900002"),
  about: "take_custody",
  subjectId: PARCEL_ID,
  reason: "Tried to give it back on three days. The shop is closed and the number is off.",
  askedAt: DEMO_NOW - 3 * HOUR,
};
const place: Request = {
  ...base,
  id: demoId("a9900003"),
  about: "open_place",
  subjectId: demoId("7e0f3a22"),
  subjectName: "Nyeri Highland",
  reason: "The signed contract and the permit are in the folder. The register is not ready.",
  endsAt: null,
  missing: ["active contract", "current compliance records"],
};
const setting: Request = {
  ...base,
  id: demoId("a9900011"),
  about: "change_setting",
  subjectId: "grants.second_person_above_value",
  reason: "Codes for cheap phones wait too long for a second person.",
  askedAt: DEMO_NOW - 40 * MINUTE,
};
const newcomer: Request = {
  ...base,
  id: demoId("a9900021"),
  about: "give_role",
  subjectId: demoId("a9900021"),
  subjectName: "Peter Kiprono",
  role: "maintenance",
  reason: "Starts on Monday. Repairs the lockers in Nakuru.",
  askedAt: DEMO_NOW - 25 * MINUTE,
};
const newcomerEvidence = {
  kind: "role",
  role: {
    name: "Peter Kiprono",
    phone: "+254700000455",
    before: [],
    after: ["maintenance"],
    isNew: true,
  },
} as const satisfies Evidence;
const moving = {
  ...newcomer,
  id: demoId("a9900022"),
  subjectName: "Amina Juma",
  role: "operations",
  reason: "Moves to the operations team.",
} as const satisfies Request;
const unagreed = {
  ...newcomer,
  id: demoId("a9900023"),
  status: "emergency",
  askedBy: null,
  askedByName: null,
  endsAt: null,
  subjectName: "Ruth Wambui",
  role: "system_admin",
  reason: "Both administrators lost their phones in one robbery.",
} as const satisfies Request;
const settingEvidence = {
  kind: "setting",
  setting: {
    name: setting.subjectId,
    description:
      "Declared value, in the quote currency, above which a code past the limit takes two people.",
    kind: "amount",
    currency: "KES",
    before: "5000.00",
    after: "7500.00",
    from: null,
  },
} as const satisfies Evidence;
const answered = {
  version: 2,
  answeredBy: COLLEAGUE,
  answeredAt: DEMO_NOW - 2 * MINUTE,
} as const;

const listStates = {
  ready: { label: "demo.state.ready" },
  placesToOpen: { label: "demo.staff.placesToOpen" },
  settingsToChange: { label: "demo.staff.settingsToChange" },
  peopleToAgree: { label: "demo.staff.peopleToAgree" },
  manyPages: { label: "demo.staff.manyPages" },
  loading: { label: "demo.state.loading" },
  empty: { label: "demo.state.empty" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;

const groupsShown: Partial<Record<keyof typeof listStates, RequestGroup>> = {
  placesToOpen: "places",
  settingsToChange: "settings",
  peopleToAgree: "people",
};
const groupOf = ({ about }: Request): RequestGroup =>
  about === "open_place"
    ? "places"
    : about === "change_setting"
      ? "settings"
      : about === "give_role"
        ? "people"
        : "parcels";

function ListScreen(props: DemoScreenProps<keyof typeof listStates>) {
  const { state } = props;
  const [filter, setFilter] = useState<RequestFilter>({
    group: groupsShown[state] ?? "parcels",
    status: "open",
  });
  const port = useMemo(() => {
    const all: readonly Request[] =
      state === "empty"
        ? []
        : [
            base,
            goods,
            { ...base, id: demoId("a9900004"), askedBy: ME, askedAt: DEMO_NOW - HOUR },
            { ...base, id: demoId("a9900005"), status: "lapsed", askedAt: DEMO_NOW - 4 * DAY },
            { ...goods, id: demoId("a9900006"), status: "approved", ...answered },
            { ...base, id: demoId("a9900007"), status: "declined", ...answered },
            place,
            { ...place, id: demoId("a9900008"), subjectName: "Embu Market", stillApplies: false },
            newcomer,
            { ...moving, askedBy: ME },
            unagreed,
            setting,
            { ...setting, id: demoId("a9900012"), subjectId: "staff.idle_minutes", askedBy: ME },
          ];
    const found: Pick<ApprovalsPort, "list"> = {
      list: async ({ group, status }) => {
        await answerFor(state, null);
        return {
          asOf: state === "stale" ? DEMO_NOW - 3 * HOUR : DEMO_NOW,
          requests: all.filter(
            (one) =>
              groupOf(one) === group &&
              (one.status === status || (status === "open" && one.status === "lapsed")),
          ),
          nextCursor: state === "manyPages" ? "next" : null,
        };
      },
    };
    return found as ApprovalsPort;
  }, [state]);
  return (
    <StaffDemo {...props}>
      <ApprovalList port={port} groups={REQUEST_GROUPS} filter={filter} onFilter={setFilter} />
    </StaffDemo>
  );
}

export const approvalsScreen = demoScreen({
  label: "demo.screen.approvals",
  menuPage: "approvals",
  person: "operations",
  states: listStates,
  Screen: ListScreen,
});

const oneStates = {
  forYou: { label: "demo.staff.forYou" },
  forYouGoods: { label: "demo.staff.forYouGoods" },
  forYouPlace: { label: "demo.staff.forYouPlace" },
  forYouSetting: { label: "demo.staff.forYouSetting" },
  forYouPerson: { label: "demo.staff.forYouPerson" },
  forYouMove: { label: "demo.staff.forYouMove" },
  roleAboutYou: { label: "demo.staff.roleAboutYou" },
  roleEmergency: { label: "demo.staff.roleEmergency" },
  settingTenfold: { label: "demo.staff.settingTenfold" },
  settingAsk: { label: "demo.staff.settingAsk" },
  settingAskerLeft: { label: "demo.staff.settingAskerLeft" },
  yourOwn: { label: "demo.staff.yourOwn" },
  takeBackAsk: { label: "demo.staff.takeBackAsk" },
  movedSince: { label: "demo.staff.movedSince" },
  otherParcel: { label: "demo.staff.otherParcel" },
  notNamed: { label: "demo.staff.notNamed" },
  unread: { label: "demo.staff.partUnread" },
  evidenceKeptBack: { label: "demo.staff.manyParcels" },
  ranOut: { label: "demo.staff.ranOut" },
  ranOutReading: { label: "demo.staff.ranOutReading" },
  placeChanged: { label: "demo.staff.placeChanged" },
  approveAsk: { label: "demo.staff.approveAsk" },
  approveDone: { label: "demo.staff.approveDone" },
  declineAsk: { label: "demo.staff.declineAsk" },
  answeredFirst: { label: "demo.staff.answeredFirst" },
  withdrawn: { label: "demo.staff.withdrawn" },
  samePerson: { label: "demo.staff.samePerson" },
  answerLost: { label: "demo.staff.answerLost" },
  lostMoved: { label: "demo.staff.lostMoved" },
  rightsGone: { label: "demo.staff.rightsGone" },
  approvedToUse: { label: "demo.staff.approvedToUse" },
  used: { label: "demo.staff.used" },
  notThere: { label: "demo.staff.notThere" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type OneState = keyof typeof oneStates;

const placeEvidence: Evidence = {
  kind: "place",
  place: {
    id: place.subjectId,
    name: "Nyeri Highland",
    kind: "point",
    status: "planned",
    address: "Highland Bookshop, Kimathi Way",
    area: "Nyeri",
    landmark: "Beside the clock tower",
    hours: [0, 1, 2, 3, 4].map((weekday) => ({ weekday, opens: "08:00:00", closes: "18:30:00" })),
    terms: { maxParcels: 40, maxDays: 10 },
  },
};

function shown(state: OneState): RequestDetails {
  const parcelOne = { ...base, asOf: DEMO_NOW, evidence: { kind: "parcel", story } } as const;
  switch (state) {
    case "forYouGoods":
      return {
        ...goods,
        asOf: DEMO_NOW,
        evidence: {
          kind: "parcel",
          story: { ...story, parcel: { ...parcel, status: "RETURNING", pickupDeadline: null } },
        },
      };
    case "forYouPlace":
      return { ...place, asOf: DEMO_NOW, evidence: placeEvidence };
    case "forYouPerson":
    case "roleAboutYou":
      return { ...newcomer, asOf: DEMO_NOW, evidence: newcomerEvidence };
    case "forYouMove":
      return {
        ...moving,
        asOf: DEMO_NOW,
        evidence: {
          kind: "role",
          role: {
            name: "Amina Juma",
            phone: "+254700000431",
            before: ["support"],
            after: ["operations"],
            isNew: false,
          },
        },
      };
    case "roleEmergency":
      return {
        ...unagreed,
        asOf: DEMO_NOW,
        evidence: {
          kind: "role",
          role: {
            name: "Ruth Wambui",
            phone: "+254700000977",
            before: ["system_admin"],
            after: ["system_admin"],
            isNew: false,
          },
        },
      };
    case "forYouSetting":
    case "settingAsk":
    case "settingAskerLeft":
      return { ...setting, asOf: DEMO_NOW, evidence: settingEvidence };
    case "settingTenfold":
      return {
        ...setting,
        asOf: DEMO_NOW,
        evidence: {
          ...settingEvidence,
          setting: { ...settingEvidence.setting, after: "50000.00" },
        },
      };
    case "placeChanged":
      return { ...place, stillApplies: false, asOf: DEMO_NOW, evidence: placeEvidence };
    case "yourOwn":
    case "takeBackAsk":
      return { ...parcelOne, askedBy: ME };
    case "movedSince":
      return { ...parcelOne, askedAt: DEMO_NOW - 3 * DAY };
    case "otherParcel":
    case "notNamed":
    case "unread":
      return { ...parcelOne, evidence: { kind: state } };
    case "evidenceKeptBack":
      return {
        ...parcelOne,
        evidence: { kind: "manyParcels", until: DEMO_NOW + 25 * MINUTE },
      };
    case "ranOut":
      return { ...parcelOne, status: "lapsed", endsAt: DEMO_NOW - HOUR };
    case "ranOutReading":
      return { ...parcelOne, endsAt: DEMO_NOW };
    case "approvedToUse":
      return { ...parcelOne, ...answered, askedBy: ME, status: "approved" };
    case "used":
      return { ...parcelOne, ...answered, status: "used", usedAt: DEMO_NOW - MINUTE };
    case "stale":
      return { ...parcelOne, asOf: DEMO_NOW - 3 * HOUR };
    default:
      return parcelOne;
  }
}

const approving: readonly DemoAct[] = [{ press: "approval.approve" }];
const approved: readonly DemoAct[] = [...approving, { press: "approval.approve" }];
const acts: Partial<Record<OneState, readonly DemoAct[]>> = {
  takeBackAsk: [{ press: "approval.takeBack" }],
  approveAsk: approving,
  approveDone: approved,
  declineAsk: [{ press: "approval.decline" }],
  answeredFirst: approved,
  withdrawn: approved,
  samePerson: approved,
  settingAsk: approving,
  roleAboutYou: approved,
  settingAskerLeft: approved,
  answerLost: approved,
  lostMoved: [...approved, { press: "staff.lost.look" }],
  rightsGone: approved,
};
const nothing: readonly DemoAct[] = [];

function onePort(state: OneState): ApprovalsPort {
  let now = shown(state);
  const answer = (status: "approved" | "declined") => async () => {
    if (state === "answeredFirst" || state === "lostMoved") {
      now = { ...now, ...answered, status: "approved" };
    }
    if (state === "withdrawn") now = { ...now, ...answered, status: "declined" };
    await decisionIn(state, {
      answeredFirst: "request_closed",
      withdrawn: "stale_version",
      samePerson: "second_person_needed",
      settingAskerLeft: "asker_left",
      roleAboutYou: "not_for_yourself",
    });
    now = { ...now, version: 2, status, answeredBy: ME, answeredAt: DEMO_NOW };
  };
  return {
    list: () => Promise.reject(noAnswer()),
    load: () =>
      state === "notThere"
        ? Promise.reject(refusal(404, "not_found"))
        : answerFor(state, null).then(() => now),
    approve: answer("approved"),
    decline: answer("declined"),
  };
}

function OneScreen(props: DemoScreenProps<OneState>) {
  const { state } = props;
  const port = useMemo(() => onePort(state), [state]);
  useActs(acts[state] ?? nothing);
  const isPlace = state === "forYouPlace" || state === "placeChanged";
  return (
    <StaffDemo {...props}>
      <ApprovalPage port={port} group={isPlace ? "places" : "parcels"} requestId={base.id} />
    </StaffDemo>
  );
}

export const approvalScreen = demoScreen({
  label: "demo.screen.approval",
  menuPage: "approvals",
  person: "operations",
  states: oneStates,
  Screen: OneScreen,
});
