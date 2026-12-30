"use client";

import { useMemo } from "react";

import { Dashboard } from "../../dashboard/Dashboard";
import { type Count, COUNTED, type Counted, type DashboardPort } from "../../dashboard/port";
import { answerFor } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "../screens/types";
import { StaffDemo } from "./StaffDemo";
import { DAY, HOUR, MINUTE } from "./story";

const states = {
  ready: { label: "demo.state.ready" },
  quiet: { label: "demo.staff.quiet" },
  partCounted: { label: "demo.staff.partCounted" },
  veryMany: { label: "demo.staff.veryMany" },
  tooFew: { label: "demo.staff.tooFew" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type State = keyof typeof states;

const waiting: Partial<Record<Counted, [number, number | null]>> = {
  calls: [1, 35 * MINUTE],
  notices: [2, 5 * HOUR],
  people: [1, 25 * MINUTE],
  approvals: [2, 12 * MINUTE],
  passedUp: [2, 30 * HOUR],
  problems: [6, 3 * DAY],
  sellers: [4, 23 * HOUR],
  devicesFlagged: [1, null],
  placesOffline: [1, null],
  placesClosing: [1, null],
};
const FAILED: readonly Counted[] = ["devicesFlagged", "devicesSilent", "problems"];

function countOf(of: Counted, state: State): Count {
  const [count, age] = state === "quiet" ? [0, null] : (waiting[of] ?? [0, null]);
  if (state === "partCounted" && FAILED.includes(of)) {
    return { of, count: null, hasMore: false, oldestAt: null };
  }
  if (state === "veryMany" && of === "problems") {
    return { of, count: 50, hasMore: true, oldestAt: null };
  }
  return { of, count, hasMore: false, oldestAt: age === null ? null : DEMO_NOW - age };
}

function Screen(props: DemoScreenProps<State>) {
  const { state } = props;
  const port = useMemo<DashboardPort>(
    () => ({
      load: () =>
        answerFor(state, {
          asOf: state === "stale" ? DEMO_NOW - 3 * HOUR : DEMO_NOW,
          version: 1,
          counts: COUNTED.map((of) => countOf(of, state)),
          tooFew:
            state === "tooFew"
              ? [
                  { team: "support", people: 2, needed: 3 },
                  { team: "operations", people: 1, needed: 3 },
                ]
              : state === "partCounted"
                ? null
                : [],
        }),
    }),
    [state],
  );
  return (
    <StaffDemo {...props}>
      <Dashboard port={port} />
    </StaffDemo>
  );
}

export const dashboardScreen = demoScreen({
  label: "demo.screen.dashboard",
  menuPage: "dashboard",
  person: "operations",
  states,
  Screen,
});
