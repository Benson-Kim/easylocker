"use client";

import "../../../lib/i18n/withMe";

import { useMemo } from "react";

import type { PutDown, WithMePort } from "../../with-me/port";
import { WithMe } from "../../with-me/WithMe";
import { answerFor } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "../screens/types";
import { decisionIn, type DemoAct, StaffDemo, useActs } from "./StaffDemo";
import { DAY, demoId, HOUR } from "./story";

const mine: PutDown = {
  id: demoId("c0440001"),
  parcelEndsIn: "24075",
  as: "RIDER",
  happenedAt: DEMO_NOW - 26 * HOUR,
  writtenAt: DEMO_NOW - 2 * HOUR,
  objection: null,
  answer: null,
};
const all: readonly PutDown[] = [
  mine,
  {
    ...mine,
    id: demoId("c0440002"),
    parcelEndsIn: "63414",
    as: "LOCATION",
    happenedAt: DEMO_NOW - 4 * DAY,
    writtenAt: DEMO_NOW - 3 * DAY,
    objection: "waiting",
  },
  {
    ...mine,
    id: demoId("c0440003"),
    parcelEndsIn: "90215",
    as: "SELLER",
    happenedAt: DEMO_NOW - 12 * DAY,
    writtenAt: DEMO_NOW - 11 * DAY,
    objection: "looked",
    answer: "not_found",
  },
];

const states = {
  ready: { label: "demo.state.ready" },
  neverAsk: { label: "demo.staff.neverAsk" },
  neverDone: { label: "demo.staff.neverDone" },
  neverSaid: { label: "demo.staff.neverSaid" },
  answerLost: { label: "demo.staff.answerLost" },
  empty: { label: "demo.state.empty" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
} as const;
type State = keyof typeof states;

const asking: readonly DemoAct[] = [{ press: "withMe.never" }];
const saying: readonly DemoAct[] = [...asking, { press: "withMe.never.confirm" }];
const acts: Partial<Record<State, readonly DemoAct[]>> = {
  neverAsk: asking,
  neverDone: saying,
  neverSaid: saying,
  answerLost: saying,
};
const noActs: readonly DemoAct[] = [];

function Screen(props: DemoScreenProps<State>) {
  const { state } = props;
  const port = useMemo<WithMePort>(() => {
    let parcels = state === "empty" ? [] : all;
    return {
      list: () =>
        answerFor(state, null).then(() => ({
          ...{ asOf: DEMO_NOW, version: 0, parcels, nextCursor: null },
        })),
      object: async ({ id }) => {
        const said = parcels.map((one) =>
          one.id === id ? { ...one, objection: "waiting" as const } : one,
        );
        if (state === "neverSaid") parcels = said;
        await decisionIn(state, { neverSaid: "already_said" });
        parcels = said;
      },
    };
  }, [state]);
  useActs(acts[state] ?? noActs);
  return (
    <StaffDemo {...props}>
      <WithMe port={port} />
    </StaffDemo>
  );
}

export const withMeScreen = demoScreen({
  label: "demo.screen.withMe",
  menuPage: "home",
  person: "support",
  states,
  Screen,
});
