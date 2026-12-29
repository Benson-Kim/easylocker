"use client";

import "../../../lib/i18n/people";

import { useMemo, useState } from "react";

import { NoticeList } from "../../notices/NoticeList";
import type { NoticesPort, StaffNotice } from "../../notices/port";
import { answerFor } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "../screens/types";
import { COLLEAGUE, decisionIn, type DemoAct, StaffDemo, useActs } from "./StaffDemo";
import { DAY, demoId, HOUR } from "./story";

const base = { version: 1, requestId: null, seen: null, canPutAway: true } as const;
const all: readonly StaffNotice[] = [
  {
    ...base,
    id: demoId("c5000001"),
    kind: "emergency_admin",
    personId: COLLEAGUE,
    personName: "Paul Gitonga",
    requestId: demoId("a9900023"),
    at: DEMO_NOW - 2 * HOUR,
  },
  {
    ...base,
    id: demoId("c5000002"),
    kind: "many_parcels",
    personId: demoId("b1000002"),
    personName: "Amina Juma",
    at: DEMO_NOW - 5 * HOUR,
  },
  {
    ...base,
    id: demoId("c5000003"),
    canPutAway: false,
    kind: "first_colleague",
    personId: demoId("b1000005"),
    personName: "Ruth Wambui",
    requestId: demoId("a9900024"),
    at: DEMO_NOW - 80 * DAY,
  },
];
const others: readonly StaffNotice[] = [
  {
    ...base,
    id: demoId("c5000004"),
    kind: "new_approver",
    personId: demoId("b1000007"),
    personName: "Peter Kiprono",
    requestId: demoId("a9900025"),
    at: DEMO_NOW - 3 * HOUR,
  },
  {
    ...base,
    id: demoId("c5000005"),
    kind: "many_parcels_in_a_day",
    personId: demoId("b1000002"),
    personName: "Amina Juma",
    at: DEMO_NOW - 9 * HOUR,
  },
];
const looked = all.map((one) => ({
  ...one,
  seen: { by: demoId("b1000006"), byName: "John Mwangi", at: DEMO_NOW - HOUR },
}));

const states = {
  ready: { label: "demo.state.ready" },
  noticeAsk: { label: "demo.staff.noticeAsk" },
  noticeDone: { label: "demo.staff.noticeDone" },
  noticeFirst: { label: "demo.staff.answeredFirst" },
  noticeNew: { label: "demo.staff.noticeNew" },
  noticesSeen: { label: "demo.staff.noticesSeen" },
  empty: { label: "demo.state.empty" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
} as const;
type State = keyof typeof states;

const asking: readonly DemoAct[] = [{ press: "notice.see" }];
const acts: Partial<Record<State, readonly DemoAct[]>> = {
  noticeAsk: asking,
  noticeDone: [...asking, { press: "notice.see" }],
  noticeFirst: [...asking, { press: "notice.see" }],
};
const noActs: readonly DemoAct[] = [];

function Screen(props: DemoScreenProps<State>) {
  const { state } = props;
  const [isSeen, setIsSeen] = useState(state === "noticesSeen");
  const port = useMemo<NoticesPort>(() => {
    let left = state === "empty" ? [] : state === "noticeNew" ? others : all;
    return {
      list: (wantsSeen) =>
        answerFor(state, null).then(() => ({
          asOf: DEMO_NOW,
          notices: wantsSeen ? looked : left,
          nextCursor: null,
        })),
      see: async ({ id }) => {
        left = left.filter((one) => one.id !== id);
        await decisionIn(state, { noticeFirst: "already_seen" });
      },
    };
  }, [state]);
  useActs(acts[state] ?? noActs);
  return (
    <StaffDemo {...props}>
      <NoticeList port={port} isSeen={isSeen} onSeen={setIsSeen} />
    </StaffDemo>
  );
}

export const noticesScreen = demoScreen({
  label: "demo.screen.notices",
  menuPage: "dashboard",
  person: "operations",
  states,
  Screen,
});
