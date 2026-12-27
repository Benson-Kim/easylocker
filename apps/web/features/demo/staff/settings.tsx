"use client";

import { useMemo } from "react";

import type {
  PastValue,
  Setting,
  SettingDetails,
  SettingsPort,
  WaitingChange,
} from "../../settings/port";
import { SettingPage } from "../../settings/SettingPage";
import { SettingsList } from "../../settings/SettingsList";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "../screens/types";
import { COLLEAGUE, decisionIn, type DemoAct, ME, StaffDemo, useActs } from "./StaffDemo";
import { DAY, demoId, HOUR, MINUTE } from "./story";

const PLACE = demoId("7e0f3a22");
const FEBRUARY = Date.parse("2027-01-31T21:00:00Z");

const waiting: Setting = {
  name: "pickup.staffed_window_hours",
  description: "Opening hours a parcel may wait at a point or desk.",
  kind: "whole_number",
  least: 1,
  most: 720,
  value: 48,
  source: "platform",
  isPerPlace: true,
  canDiffer: true,
  isUsed: true,
  needsTwo: false,
};
const only = { isPerPlace: false, canDiffer: false, source: "default" } as const;
const setting = (name: string, description: string, change: Partial<Setting>): Setting => ({
  ...waiting,
  name,
  description,
  source: "default",
  ...change,
});
const offlineCodes = setting(
  "grants.offline_cap_hours",
  "The longest a code can be checked on a device without contact.",
  { ...only, value: 72, most: 336, needsTwo: true },
);
const tries = setting("grants.max_tries", "How many wrong codes lock a grant.", {
  ...only,
  value: 5,
  least: 3,
  most: 10,
});
const digits = setting("grants.code_length", "How many digits a one-time code has.", {
  ...only,
  value: 6,
  least: 6,
  most: 10,
  isUsed: false,
});
const secondPerson = setting(
  "grants.second_person_above_value",
  "Declared value, in the quote currency, above which a code past the limit takes two people.",
  { ...only, kind: "amount", value: "5000.00", least: null, most: null, needsTwo: true },
);
const currency = setting("pricing.currency", "The currency every quote is made in.", {
  ...only,
  kind: "currency",
  value: "KES",
  least: null,
  most: null,
});
const interim = setting(
  "locations.interim_activation",
  "Whether two people may open a location before its contract and compliance are on record.",
  { ...only, kind: "switch", value: true, least: null, most: null, needsTwo: true },
);
const all: readonly Setting[] = [
  setting(
    "capacity.reservation_hours",
    "How long a place at a location is kept for a parcel that its seller has not handed over.",
    { value: 24, most: 336 },
  ),
  digits,
  offlineCodes,
  tries,
  secondPerson,
  interim,
  setting(
    "pickup.minimum_notice_hours",
    "Opening hours a recipient has at least to collect, from the moment they are told.",
    { value: 24 },
  ),
  waiting,
  currency,
  setting("sellers.parcels_per_day", "How many parcels a seller may book in one day.", {
    isPerPlace: false,
    value: 10,
    most: 100_000,
  }),
  setting("storage.keep_photos_days", "How long photos of parcels are kept.", {
    ...only,
    value: 90,
    most: 365,
    isUsed: false,
  }),
];

const past = (revision: number, change: Partial<PastValue>): PastValue => ({
  id: demoId(`b5b5000${revision}`),
  revision,
  value: 48,
  from: DEMO_NOW - 79 * DAY,
  by: COLLEAGUE,
  savedAt: DEMO_NOW - 79 * DAY,
  reason: null,
  approvedBy: null,
  ...change,
});
const first = past(1, { value: 72, from: DEMO_NOW - 84 * DAY, savedAt: DEMO_NOW - 84 * DAY });
const details: SettingDetails = {
  ...waiting,
  asOf: DEMO_NOW,
  version: 2,
  currency: "KES",
  placeName: null,
  history: { items: [past(2, {}), first], hasMore: false },
  keepsReason: true,
  waiting: null,
};
const plan = past(3, { value: 72, from: FEBRUARY, by: ME, savedAt: DEMO_NOW - HOUR });
const planned: Partial<SettingDetails> = {
  version: 3,
  history: { items: [plan, past(2, {}), first], hasMore: false },
};
const twoPeople: Partial<SettingDetails> = {
  ...secondPerson,
  source: "platform",
  version: 1,
  history: {
    items: [
      past(1, {
        value: "5000.00",
        reason: "Most parcels are worth less, so support is not held up.",
        approvedBy: ME,
      }),
    ],
    hasMore: false,
  },
};
const asked: WaitingChange = {
  id: demoId("a9900011"),
  value: "7500.00",
  from: null,
  reason: "Codes for cheap phones wait too long for a second person.",
  by: COLLEAGUE,
  askedAt: DEMO_NOW - 40 * MINUTE,
  endsAt: DEMO_NOW + 3 * DAY,
};
const never: Partial<SettingDetails> = { version: 0, history: { items: [], hasMore: false } };

const nothing: readonly DemoAct[] = [];

const listStates = {
  ready: { label: "demo.state.ready" },
  setPlace: { label: "demo.staff.setPlace" },
  setSearch: { label: "demo.staff.setSearch" },
  noMatch: { label: "demo.staff.noMatch" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
const listActs: Partial<Record<keyof typeof listStates, readonly DemoAct[]>> = {
  setSearch: [{ fill: "settings.find", with: "code" }],
  noMatch: [{ fill: "settings.find", with: "xyz" }],
};
const none: SettingsPort = {
  list: () => Promise.reject(noAnswer()),
  load: () => Promise.reject(noAnswer()),
  change: () => Promise.reject(noAnswer()),
};

function ListScreen(props: DemoScreenProps<keyof typeof listStates>) {
  const { state } = props;
  const isPlace = state === "setPlace";
  const port = useMemo<SettingsPort>(
    () => ({
      ...none,
      list: (placeId) =>
        answerFor(state, null).then(() => ({
          asOf: DEMO_NOW,
          settings: placeId === null ? all : all.filter((one) => one.isPerPlace),
          currency: "KES",
          placeName: placeId === null ? null : "Nakuru Milimani",
        })),
    }),
    [state],
  );
  useActs(listActs[state] ?? nothing);
  return (
    <StaffDemo {...props}>
      <SettingsList port={port} placeId={isPlace ? PLACE : null} />
    </StaffDemo>
  );
}

export const settingsScreen = demoScreen({
  label: "demo.screen.settings",
  menuPage: "settings",
  person: "operations",
  states: listStates,
  Screen: ListScreen,
});

const oneStates = {
  setHours: { label: "demo.staff.setHours" },
  setAmount: { label: "demo.staff.setAmount" },
  setSwitch: { label: "demo.staff.setSwitch" },
  setCurrency: { label: "demo.staff.setCurrency" },
  setUnused: { label: "demo.staff.setUnused" },
  setOnePlace: { label: "demo.staff.setOnePlace" },
  setPlanned: { label: "demo.staff.setPlanned" },
  setTakeBack: { label: "demo.staff.setTakeBack" },
  setWrong: { label: "demo.staff.setWrong" },
  setNoHistory: { label: "demo.staff.setNoHistory" },
  tenfold: { label: "demo.staff.tenfold" },
  tenfoldWrong: { label: "demo.staff.tenfoldWrong" },
  saveAsk: { label: "demo.staff.saveAsk" },
  saved: { label: "demo.staff.saved" },
  changed: { label: "demo.staff.changed" },
  answerLost: { label: "demo.staff.answerLost" },
  lostSame: { label: "demo.staff.lostSame" },
  lostMoved: { label: "demo.staff.lostMoved" },
  setTwoAsk: { label: "demo.staff.setTwoAsk" },
  setTwoAsked: { label: "demo.staff.setTwoAsked" },
  setWaiting: { label: "demo.staff.setWaiting" },
  setAskedFirst: { label: "demo.staff.setAskedFirst" },
  signInAgain: { label: "demo.staff.signInAgain" },
  readOnly: { label: "demo.staff.readOnly" },
  notThere: { label: "demo.staff.notThere" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type OneState = keyof typeof oneStates;

const changes: Partial<Record<OneState, Partial<SettingDetails>>> = {
  setAmount: { ...secondPerson, ...never },
  tenfold: { ...secondPerson, ...never },
  tenfoldWrong: { ...secondPerson, ...never },
  setSwitch: { ...interim, ...never },
  setCurrency: { ...currency, ...never },
  setUnused: { ...digits, ...never },
  setOnePlace: { ...never, placeName: "Nakuru Milimani" },
  setPlanned: planned,
  setTakeBack: planned,
  setNoHistory: { history: null },
  setTwoAsk: twoPeople,
  setTwoAsked: twoPeople,
  setAskedFirst: twoPeople,
  signInAgain: twoPeople,
  setWaiting: { ...twoPeople, waiting: asked },
};
const hoursTyped: DemoAct = { fill: "setting.newValue.unit.openHours", with: "72" };
const save: DemoAct = { press: "staff.save" };
const sent: readonly DemoAct[] = [hoursTyped, save, { press: "setting.save" }];
const later: readonly DemoAct[] = [
  hoursTyped,
  { choose: "setting.start.later" },
  { fill: "setting.start.day", with: "2027-02-01" },
  save,
];
const askTwo: readonly DemoAct[] = [
  { fillLast: "text", with: "7500" },
  { write: "Codes for cheap phones wait too long for a second person." },
  save,
];
const askedTwo: readonly DemoAct[] = [...askTwo, { press: "setting.ask" }];
const acts: Partial<Record<OneState, readonly DemoAct[]>> = {
  setWrong: [{ fill: "setting.newValue.unit.openHours", with: "0" }, save],
  setTakeBack: [{ press: "setting.takeBack" }],
  setSwitch: [{ choose: "setting.off" }],
  setCurrency: [{ fill: "setting.newValue", with: "UGX" }],
  saveAsk: later,
  saved: [...later, { press: "setting.save" }],
  changed: sent,
  answerLost: sent,
  lostSame: [...sent, { press: "staff.lost.look" }],
  lostMoved: [...sent, { press: "staff.lost.look" }],
  setTwoAsk: askTwo,
  setTwoAsked: askedTwo,
  setAskedFirst: askedTwo,
  signInAgain: askedTwo,
};
/** The label holds the currency, so these two are found by what is in the field above. */
const inKes: Partial<Record<OneState, readonly DemoAct[]>> = {
  tenfold: [{ fillLast: "text", with: "50000" }],
  tenfoldWrong: [{ fillLast: "text", with: "50000" }, save],
};

function onePort(state: OneState): SettingsPort {
  let now: SettingDetails = { ...details, ...changes[state] };
  return {
    ...none,
    load: () =>
      state === "notThere"
        ? Promise.reject(refusal(404, "unknown_setting"))
        : answerFor(state, null).then(() => now),
    change: async ({ value, from, reason, needsTwo }) => {
      if (needsTwo) {
        if (state === "setAskedFirst") now = { ...now, waiting: asked };
        await decisionIn(state, { setAskedFirst: "setting_already_requested" });
        const mine = { value, from, reason: reason ?? "", by: ME, askedAt: DEMO_NOW };
        now = { ...now, waiting: { ...asked, ...mine } };
        return;
      }
      const version = now.version + 1;
      const by = (who: string, what: PastValue["value"], when: number | null): SettingDetails => ({
        ...now,
        version,
        value: when === null ? what : now.value,
        history: {
          items: [
            past(version, {
              ...{ value: what, by: who, from: when ?? DEMO_NOW, savedAt: DEMO_NOW },
            }),
            ...(now.history?.items ?? []),
          ],
          hasMore: false,
        },
      });
      if (state === "changed") now = by(COLLEAGUE, 60, null);
      if (state === "lostMoved") now = by(ME, value, from);
      await decisionIn(state);
      now = by(ME, value, from);
    },
  };
}

function OneScreen(props: DemoScreenProps<OneState>) {
  const { state } = props;
  const port = useMemo(() => onePort(state), [state]);
  useActs(acts[state] ?? inKes[state] ?? nothing);
  return (
    <StaffDemo {...props} without={state === "readOnly" ? ["settings.manage"] : []}>
      <SettingPage
        port={port}
        name={waiting.name}
        placeId={state === "setOnePlace" ? PLACE : null}
      />
    </StaffDemo>
  );
}

export const settingScreen = demoScreen({
  label: "demo.screen.setting",
  menuPage: "settings",
  person: "operations",
  states: oneStates,
  Screen: OneScreen,
});
