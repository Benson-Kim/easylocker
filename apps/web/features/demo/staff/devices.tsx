"use client";

import { useMemo, useState } from "react";

import { DeviceList } from "../../devices/DeviceList";
import { DevicePage } from "../../devices/DevicePage";
import type {
  Device,
  DeviceDetails,
  DeviceFilter,
  DevicesPort,
  DeviceStatus,
} from "../../devices/port";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "../screens/types";
import { COLLEAGUE, decisionIn, type DemoAct, ME, StaffDemo, useActs } from "./StaffDemo";
import { DAY, demoId, HOUR, MINUTE } from "./story";

const phone: Device = {
  id: demoId("4a7c91e0"),
  version: 3,
  kind: "field_phone",
  status: "active",
  userId: demoId("5d5d0001"),
  placeId: null,
  appVersion: "3.2.0",
  model: "Mfano A1",
  keyKept: "TEE",
  lastHeardAt: DEMO_NOW - MINUTE,
  batteryPercent: 64,
  lastNumber: 318,
  completeThrough: 318,
  replacesId: null,
  flag: null,
  pairedAt: DEMO_NOW - 79 * DAY,
  blocked: null,
  held: null,
};
const other = (first: string, change: Partial<Device>): Device => ({
  ...phone,
  id: demoId(first),
  ...change,
});
const shop = { userId: null, placeId: demoId("7e0f0001") };
const silent: Partial<Device> = {
  ...shop,
  lastHeardAt: DEMO_NOW - 44 * HOUR,
  batteryPercent: 22,
  lastNumber: 407,
  completeThrough: 407,
};
const waiting: Partial<Device> = {
  version: 1,
  status: "registered",
  lastHeardAt: null,
  batteryPercent: null,
  lastNumber: 0,
  completeThrough: 0,
  pairedAt: DEMO_NOW - 32 * MINUTE,
};
const old = other("4a7c0009", {
  lastHeardAt: DEMO_NOW - 5 * HOUR,
  batteryPercent: 4,
  lastNumber: 207,
  completeThrough: 204,
});
const devices: readonly Device[] = [
  other("4a7c0001", { flag: "BAD_SIGNATURE", appVersion: "3.1.4" }),
  other("4a7c0002", { ...waiting, replacesId: old.id }),
  other("4a7c0003", silent),
  other("4a7c0004", { status: "suspended", userId: ME }),
  other("4a7c0005", { ...shop, kind: "desk", completeThrough: 311, appVersion: "2.9.1" }),
  phone,
  other("4a7c0006", {
    status: "revoked",
    blocked: { at: DEMO_NOW - 2 * HOUR, reason: "REPORTED_LOST", trusted: 210 },
  }),
];

const details: DeviceDetails = {
  ...phone,
  asOf: DEMO_NOW,
  placeName: null,
  old: null,
  problems: { items: [], hasMore: false },
};

const nothing: readonly DemoAct[] = [];
const nowhere = () => Promise.reject(noAnswer());
const none: DevicesPort = {
  list: nowhere,
  load: nowhere,
  approve: nowhere,
  hold: nowhere,
  release: nowhere,
  block: nowhere,
};

const listStates = {
  ready: { label: "demo.state.ready" },
  noMatch: { label: "demo.staff.noMatch" },
  manyPages: { label: "demo.state.manyPages" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;

const matches = ({ status, flag, lastHeardAt }: Device, show: DeviceFilter["show"]) => {
  if (show === "flagged") return flag !== null;
  if (show === "silent") return status === "active" && (lastHeardAt ?? 0) < DEMO_NOW - DAY;
  return show === null || status === show;
};

function ListScreen(props: DemoScreenProps<keyof typeof listStates>) {
  const { state } = props;
  const [filter, setFilter] = useState<DeviceFilter>({
    show: null,
    kind: state === "noMatch" ? "locker_controller" : null,
  });
  const port = useMemo<DevicesPort>(
    () => ({
      ...none,
      list: ({ show, kind }, cursor) =>
        answerFor(state, null).then(() => ({
          asOf: DEMO_NOW,
          devices: devices.filter(
            (one) => matches(one, show) && (kind === null || one.kind === kind),
          ),
          nextCursor: state === "manyPages" && cursor === null ? "next" : null,
        })),
    }),
    [state],
  );
  return (
    <StaffDemo {...props}>
      <DeviceList port={port} filter={filter} onFilter={setFilter} />
    </StaffDemo>
  );
}

export const devicesScreen = demoScreen({
  label: "demo.screen.devices",
  menuPage: "devices",
  person: "operations",
  states: listStates,
  Screen: ListScreen,
});

const oneStates = {
  devWorking: { label: "demo.staff.devWorking" },
  devMore: { label: "demo.staff.devMore" },
  devReplaces: { label: "demo.staff.devReplaces" },
  devOldUnread: { label: "demo.staff.devOldUnread" },
  devOwn: { label: "demo.staff.devOwn" },
  devApproveAsk: { label: "demo.staff.devApproveAsk" },
  devUnchecked: { label: "demo.staff.devUnchecked" },
  devPairedByYou: { label: "demo.staff.devPairedByYou" },
  devRejectAsk: { label: "demo.staff.devRejectAsk" },
  devSilent: { label: "demo.staff.devSilent" },
  devFlagged: { label: "demo.staff.devFlagged" },
  devHoldAsk: { label: "demo.staff.devHoldAsk" },
  devHeld: { label: "demo.staff.devHeld" },
  devReleaseAsk: { label: "demo.staff.devReleaseAsk" },
  devBlockAsk: { label: "demo.staff.devBlockAsk" },
  devBlockGap: { label: "demo.staff.devBlockGap" },
  devBlocked: { label: "demo.staff.devBlocked" },
  devRevokedMeanwhile: { label: "demo.staff.devRevokedMeanwhile" },
  answerLost: { label: "demo.staff.answerLost" },
  lostSame: { label: "demo.staff.lostSame" },
  lostMoved: { label: "demo.staff.lostMoved" },
  readOnly: { label: "demo.staff.readOnly" },
  notThere: { label: "demo.staff.notThere" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type OneState = keyof typeof oneStates;

const replacing: Partial<DeviceDetails> = { ...waiting, replacesId: old.id, old };
const late = {
  id: demoId("e0e00001"),
  title: { kind: "revoked_device", missing: null },
  raisedAt: DEMO_NOW - 20 * MINUTE,
};
const blocked = { at: DEMO_NOW - 2 * HOUR, reason: "REPORTED_LOST", trusted: 210 };
const changes: Partial<Record<OneState, Partial<DeviceDetails>>> = {
  devMore: waiting,
  devReplaces: replacing,
  devApproveAsk: replacing,
  devUnchecked: waiting,
  devPairedByYou: waiting,
  devRejectAsk: waiting,
  devOldUnread: { ...replacing, old: "unread" },
  devOwn: { ...waiting, userId: ME },
  devSilent: { ...silent, placeName: "Thika Section 9" },
  devFlagged: { flag: "BAD_SIGNATURE", keyKept: "APP_MEMORY" },
  devHeld: {
    status: "suspended",
    held: {
      at: DEMO_NOW - 3 * HOUR,
      reason: "LOST",
      note: "Left in a matatu near Naivasha",
      by: COLLEAGUE,
    },
  },
  devReleaseAsk: { status: "suspended" },
  devBlockGap: { completeThrough: 311 },
  devBlocked: {
    status: "revoked",
    lastNumber: 219,
    completeThrough: 219,
    blocked,
    problems: { items: [late, { ...late, id: demoId("e0e00002") }], hasMore: false },
  },
};

const approving: readonly DemoAct[] = [{ press: "device.approve" }, { press: "device.approve" }];
const checkedToo: readonly DemoAct[] = [
  { press: "device.approve" },
  { choose: "device.checked" },
  { press: "device.approve" },
];
const blocking: readonly DemoAct[] = [
  { press: "device.block" },
  { choose: "device.block.reason.REPORTED_LOST" },
];
const block: readonly DemoAct[] = [...blocking, { press: "device.block" }];
const acts: Partial<Record<OneState, readonly DemoAct[]>> = {
  devApproveAsk: [{ press: "device.approve" }],
  devUnchecked: approving,
  devPairedByYou: checkedToo,
  devRejectAsk: [{ press: "device.reject" }],
  devHoldAsk: [{ press: "device.hold" }, { choose: "device.hold.reason.STOLEN" }],
  devReleaseAsk: [{ press: "device.release" }],
  devBlockAsk: blocking,
  devBlockGap: block,
  devRevokedMeanwhile: block,
  answerLost: block,
  lostSame: [...block, { press: "staff.lost.look" }],
  lostMoved: [...block, { press: "staff.lost.look" }],
};

function onePort(state: OneState): DevicesPort {
  let now: DeviceDetails = { ...details, ...changes[state] };
  const goTo = (status: DeviceStatus) => async () => {
    const moved: DeviceDetails = {
      ...now,
      status,
      version: now.version + 1,
      blocked: status === "revoked" ? { ...blocked, trusted: now.lastNumber } : null,
    };
    if (state === "devRevokedMeanwhile" || state === "lostMoved") now = moved;
    await decisionIn(state, {
      devPairedByYou: "own_device",
      devRevokedMeanwhile: "device_revoked",
    });
    now = moved;
  };
  return {
    ...none,
    load: () =>
      state === "notThere"
        ? Promise.reject(refusal(404, "not_found"))
        : answerFor(state, null).then(() => now),
    approve: goTo("active"),
    hold: goTo("suspended"),
    release: goTo("active"),
    block: goTo("revoked"),
  };
}

function OneScreen(props: DemoScreenProps<OneState>) {
  const { state } = props;
  const port = useMemo(() => onePort(state), [state]);
  useActs(acts[state] ?? nothing);
  return (
    <StaffDemo {...props} without={state === "readOnly" ? ["devices.manage"] : []}>
      <DevicePage port={port} deviceId={phone.id} />
    </StaffDemo>
  );
}

export const deviceScreen = demoScreen({
  label: "demo.screen.device",
  menuPage: "devices",
  person: "operations",
  states: oneStates,
  Screen: OneScreen,
});
