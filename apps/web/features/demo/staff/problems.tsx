"use client";

import { useMemo, useState } from "react";

import type {
  DeviceRecord,
  Problem,
  ProblemDetails,
  ProblemFilter,
  ProblemsPort,
} from "../../problems/port";
import { ProblemList } from "../../problems/ProblemList";
import { ProblemPage } from "../../problems/ProblemPage";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "../screens/types";
import { COLLEAGUE, decisionIn, type DemoAct, ME, NOTE, StaffDemo, useActs } from "./StaffDemo";

const MINUTE = 60_000;
const HOUR = 60 * MINUTE;
const DAY = 24 * HOUR;

const id = (first: string) => `${first}-0000-4000-8000-000000000000`;
const PARCEL = id("4821a701");
const PHONE = id("2bc4d118");
const NAKURU = id("7e0f3a22");
const LANET = id("9d51c4b7");
const RIDER = id("51aa07fe");

function problem(first: string, change: Partial<Problem>): Problem {
  return {
    id: id(first),
    version: 1,
    kind: "not_holder",
    status: "open",
    parcelId: PARCEL,
    deviceId: PHONE,
    missing: null,
    personId: null,
    objection: null,
    unlikeCorrection: null,
    answer: null,
    reviewerId: null,
    reviewerName: null,
    raisedAt: DEMO_NOW - 5 * HOUR,
    dueAt: null,
    settled: null,
    ...change,
  };
}

const waiting: readonly Problem[] = [
  problem("00000001", { kind: "quarantined", parcelId: null, raisedAt: DEMO_NOW - HOUR }),
  problem("00000002", { kind: "grant_reused", raisedAt: DEMO_NOW - 2 * HOUR }),
  problem("00000003", { kind: "bad_grant", raisedAt: DEMO_NOW - 3 * HOUR }),
  problem("00000004", {}),
  problem("00000005", {
    kind: "sequence_gap",
    parcelId: null,
    missing: { first: 212, last: 214 },
    raisedAt: DEMO_NOW - 26 * HOUR,
  }),
  problem("00000006", { kind: "unconfirmed", raisedAt: DEMO_NOW - 3 * DAY }),
];
const calls: readonly Problem[] = [
  problem("0000000a", {
    ...{ kind: "code_locked", deviceId: null },
    ...{ raisedAt: DEMO_NOW - 40 * MINUTE, dueAt: DEMO_NOW - 10 * MINUTE },
  }),
  problem("0000000b", {
    ...{ kind: "rider_silent", parcelId: null, deviceId: null, personId: RIDER },
    ...{ raisedAt: DEMO_NOW - 6 * MINUTE, dueAt: DEMO_NOW + 9 * MINUTE },
  }),
];
const settled = {
  ruling: "rejected",
  reason: "Lanet read a different label. They typed this one by mistake.",
  by: COLLEAGUE,
  byName: "Paul Gitonga",
  at: DEMO_NOW - 20 * MINUTE,
} as const;

const record: DeviceRecord = {
  id: id("e0000001"),
  deviceId: PHONE,
  number: 88,
  kind: "TRANSFER",
  state: "conflict",
  flags: [],
  deviceTime: DEMO_NOW - 2 * DAY - 68 * MINUTE,
  receivedAt: DEMO_NOW - 5 * HOUR,
  movement: {
    from: { kind: "RIDER", id: RIDER },
    to: { kind: "LOCATION", id: LANET },
    hasCode: false,
    distanceM: null,
    photos: 0,
    paperTime: null,
  },
  said: JSON.stringify(
    {
      parcel_id: PARCEL,
      from_holder: { kind: "RIDER", id: RIDER },
      to_holder: { kind: "LOCATION", id: LANET },
      distance_to_place_m: null,
    },
    null,
    2,
  ),
};

const details: ProblemDetails = {
  ...problem("00000004", { status: "in_review", version: 2, reviewerId: ME }),
  asOf: DEMO_NOW,
  second: null,
  wrote: null,
  ourWord: null,
  notes: [],
  records: [record],
  parcel: {
    id: PARCEL,
    trackingNumber: "4820991763414",
    status: "AT_POINT",
    lastHandoff: {
      movement: "TRANSFER",
      from: { kind: "RIDER", organisation: "Mwendo Carriers", person: null, place: null },
      to: { kind: "LOCATION", organisation: null, person: null, place: "Nakuru" },
      occurredAt: DEMO_NOW - 2 * DAY - 41 * MINUTE,
      recordedAt: DEMO_NOW - 2 * DAY - 41 * MINUTE,
      isUnconfirmed: false,
      isOnPaper: false,
      isCorrection: false,
      correctionId: null,
    },
    askedBack: null,
  },
  device: {
    id: PHONE,
    status: "active",
    userId: null,
    lastHeardAt: DEMO_NOW - 12 * MINUTE,
    completeThrough: 91,
    lastNumber: 91,
  },
  placeNames: { [NAKURU]: "Nakuru", [LANET]: "Lanet" },
};
const gap: ProblemDetails = {
  ...details,
  kind: "sequence_gap",
  status: "open",
  version: 1,
  reviewerId: null,
  parcelId: null,
  parcel: null,
  missing: { first: 212, last: 214 },
  records: [],
  device: { ...details.device, completeThrough: 211, lastNumber: 223 } as ProblemDetails["device"],
};

const listStates = {
  ready: { label: "demo.state.ready" },
  callsFirst: { label: "demo.staff.callsFirst" },
  callsUnread: { label: "demo.staff.callsUnread" },
  manyPages: { label: "demo.staff.manyPages" },
  settledList: { label: "demo.staff.settledList" },
  loading: { label: "demo.state.loading" },
  empty: { label: "demo.state.empty" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;

function ListScreen(props: DemoScreenProps<keyof typeof listStates>) {
  const { state } = props;
  const [filter, setFilter] = useState<ProblemFilter>({
    status: state === "settledList" ? "resolved" : "open",
    kind: null,
    whose: "anyone",
  });
  const port = useMemo(() => {
    const all: readonly Problem[] =
      state === "empty"
        ? []
        : [
            ...waiting,
            ...(state === "callsFirst" ? calls : []),
            problem("00000007", {
              status: "in_review",
              reviewerId: COLLEAGUE,
              reviewerName: "Paul Gitonga",
              kind: "wrong_device",
            }),
            problem("00000008", {
              status: "escalated",
              reviewerId: ME,
              kind: "revoked_device",
              raisedAt: DEMO_NOW - DAY,
            }),
            problem("00000009", {
              status: "resolved",
              reviewerId: COLLEAGUE,
              reviewerName: "Paul Gitonga",
              settled,
            }),
          ];
    const found: Pick<ProblemsPort, "list"> = {
      list: async ({ status, kind, whose }, cursor) => {
        await answerFor(state, null);
        const problems = all.filter(
          (one) =>
            one.status === status &&
            (kind === null || one.kind === kind) &&
            (whose === "anyone" || one.reviewerId === (whose === "me" ? ME : null)),
        );
        const isStart = status === "open" && kind === null && whose === "anyone";
        const count = (of: string) => all.filter((one) => one.status === of).length;
        return {
          ...(isStart && state === "callsFirst"
            ? { urgent: { problems: calls, hasMore: false } }
            : {}),
          ...(isStart && state === "callsUnread" ? { urgent: null } : {}),
          asOf: state === "stale" ? DEMO_NOW - 3 * HOUR : DEMO_NOW,
          counts:
            state === "callsUnread"
              ? null
              : {
                  ...{ open: count("open"), in_review: count("in_review") },
                  ...{ escalated: count("escalated"), overdue: state === "callsFirst" ? 1 : 0 },
                  mine: all.filter((one) => one.reviewerId === ME).length,
                },
          problems:
            state !== "manyPages" ? problems : cursor ? problems.slice(3) : problems.slice(0, 3),
          nextCursor: state === "manyPages" && cursor === null ? "next" : null,
        };
      },
    };
    return found as ProblemsPort;
  }, [state]);
  return (
    <StaffDemo {...props}>
      <ProblemList port={port} filter={filter} onFilter={setFilter} />
    </StaffDemo>
  );
}

export const problemsScreen = demoScreen({
  label: "demo.screen.problems",
  menuPage: "problems",
  person: "support",
  states: listStates,
  Screen: ListScreen,
});

const oneStates = {
  mine: { label: "demo.staff.mine" },
  open: { label: "demo.staff.open" },
  colleague: { label: "demo.staff.colleague" },
  passedUp: { label: "demo.staff.passedUp" },
  readOnly: { label: "demo.staff.readOnly" },
  own: { label: "demo.staff.own" },
  nothingChosen: { label: "demo.staff.nothingChosen" },
  secretNote: { label: "demo.staff.secretNote" },
  acceptAsk: { label: "demo.staff.acceptAsk" },
  rejectAsk: { label: "demo.staff.rejectAsk" },
  answerLost: { label: "demo.staff.answerLost" },
  lostSame: { label: "demo.staff.lostSame" },
  lostMoved: { label: "demo.staff.lostMoved" },
  lostStill: { label: "demo.staff.lostStill" },
  decidedFirst: { label: "demo.staff.decidedFirst" },
  holderMoved: { label: "demo.staff.holderMoved" },
  changed: { label: "demo.staff.changed" },
  rightsGone: { label: "demo.staff.rightsGone" },
  signInAgain: { label: "demo.staff.signInAgain" },
  broken: { label: "demo.staff.broken" },
  settled: { label: "demo.staff.settled" },
  threeRecords: { label: "demo.staff.threeRecords" },
  quarantined: { label: "demo.staff.quarantined" },
  riderSilent: { label: "demo.staff.riderSilent" },
  riderNumbers: { label: "demo.staff.riderNumbers" },
  riderFound: { label: "demo.staff.riderFound" },
  leftParcels: { label: "demo.staff.leftParcels" },
  objection: { label: "demo.staff.objection" },
  objectionPart: { label: "demo.staff.objectionPart" },
  sellerDenies: { label: "demo.staff.sellerDenies" },
  recipientDenies: { label: "demo.staff.recipientDenies" },
  answerMissing: { label: "demo.staff.answerMissing" },
  recordUnchanged: { label: "demo.staff.recordUnchanged" },
  handedOver: { label: "demo.staff.handedOver" },
  handOverAsk: { label: "demo.staff.handOverAsk" },
  numberObjected: { label: "demo.staff.numberObjected" },
  unlikeCorrection: { label: "demo.staff.unlikeCorrection" },
  gap: { label: "demo.staff.gap" },
  gapAsk: { label: "demo.staff.gapAsk" },
  gapYoung: { label: "demo.staff.gapYoung" },
  gapArrived: { label: "demo.staff.gapArrived" },
  notThere: { label: "demo.staff.notThere" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type OneState = keyof typeof oneStates;

function shown(state: OneState): ProblemDetails {
  switch (state) {
    case "open":
      return { ...details, status: "open", version: 1, reviewerId: null };
    case "colleague":
      return { ...details, reviewerId: COLLEAGUE, reviewerName: "Paul Gitonga" };
    case "passedUp":
      return { ...details, status: "escalated" };
    case "own":
      return { ...details, device: details.device && { ...details.device, userId: ME } };
    case "settled":
      return { ...details, status: "resolved", settled };
    case "stale":
      return { ...details, asOf: DEMO_NOW - 3 * HOUR };
    case "threeRecords":
      return {
        ...details,
        records: [1, 2, 3].map((one) => ({
          ...record,
          id: id(`e000000${one}`),
          deviceId: id(`2bc4d11${one}`),
          flags: one === 2 ? ["CLOCK_SUSPECT", "AFTER_GAP"] : [],
        })),
        placeNames: {},
      };
    case "quarantined":
      return {
        ...details,
        kind: "quarantined",
        parcelId: null,
        parcel: null,
        records: [
          { ...record, movement: null, said: null, deviceTime: null, number: null, kind: null },
        ],
      };
    case "objection":
    case "objectionPart":
      return {
        ...{ ...details, kind: "unconfirmed", objection: "holder", records: [] },
        ...{ deviceId: null, device: null, dueAt: DEMO_NOW + 20 * HOUR },
        wrote: {
          from: { kind: "LOCATION", id: NAKURU },
          to: { kind: "LOCATION", id: LANET },
          names: {
            [NAKURU]: { id: NAKURU, name: "Nakuru", detail: "Nakuru", phoneEnd: null },
            [LANET]: { id: LANET, name: "Lanet", detail: "Nakuru", phoneEnd: null },
          },
          happenedAt: DEMO_NOW - DAY,
          evidence: "The place looked at its shelf. Mary read the label to me.",
          people: [
            { id: state === "objectionPart" ? ME : COLLEAGUE, name: "Paul Gitonga" },
            { id: id("b1000005"), name: "Ruth Wambui" },
          ],
          approvalId: id("a9900031"),
        },
      };
    case "recipientDenies":
    case "answerMissing":
    case "recordUnchanged":
      return {
        ...{ ...details, kind: "unconfirmed", objection: "recipient", records: [] },
        ...{ deviceId: null, device: null, dueAt: DEMO_NOW + 20 * HOUR },
        parcel: details.parcel && { ...details.parcel, status: "DELIVERED" },
        ourWord: {
          giver: { kind: "LOCATION", id: LANET },
          people: [
            { id: COLLEAGUE, name: "Paul Gitonga" },
            { id: id("b1000005"), name: "Ruth Wambui" },
          ],
          writtenAt: DEMO_NOW - 5 * HOUR,
          objectUntil: DEMO_NOW + 19 * HOUR,
          said: "by_calling",
          saidAt: DEMO_NOW - HOUR,
          isUndone: false,
          answer: null,
          mayStillChange: true,
        },
        notes: [
          {
            ...{ kind: "said", text: "Was at work the whole day.", byName: "Paul Gitonga" },
            ...{ toName: null, at: DEMO_NOW - HOUR },
          },
        ],
      };
    case "handedOver":
      return {
        ...details,
        notes: [
          {
            ...{ kind: "handed_over", text: "Lanet calls back at noon. Ask what is on the shelf." },
            ...{ byName: "Paul Gitonga", toName: "Mercy Njoki", at: DEMO_NOW - 40 * MINUTE },
          },
        ],
      };
    case "numberObjected":
      return {
        ...{ ...details, kind: "number_change_objected", status: "open", reviewerId: null },
        ...{ records: [], deviceId: null, device: null, dueAt: DEMO_NOW + 3 * HOUR },
      };
    case "sellerDenies":
      return {
        ...{ ...details, kind: "unconfirmed", objection: "seller", records: [] },
        ...{ deviceId: null, device: null, personId: COLLEAGUE, dueAt: DEMO_NOW + 20 * HOUR },
        parcel: details.parcel && {
          ...details.parcel,
          status: "RETURNING",
          askedBack: { by: "OUR_STAFF", staffReason: "SELLER_ASKED" },
        },
      };
    case "unlikeCorrection":
      return { ...details, unlikeCorrection: "to" };
    case "riderSilent":
    case "riderNumbers":
    case "riderFound":
    case "leftParcels":
      return {
        ...details,
        kind: state === "leftParcels" ? "left_with_parcels" : "rider_silent",
        ...{ parcelId: null, parcel: null, deviceId: null, device: null, records: [] },
        personId: RIDER,
        raisedAt: DEMO_NOW - 6 * MINUTE,
        dueAt: DEMO_NOW + 9 * MINUTE,
      };
    case "gap":
    case "gapAsk":
    case "gapYoung":
      return gap;
    case "gapArrived":
      return { ...gap, device: details.device && { ...details.device, completeThrough: 223 } };
    default:
      return details;
  }
}

const accept: readonly DemoAct[] = [
  { choose: "problem.decide.accepted" },
  { write: NOTE },
  { press: "problem.decide.next" },
];
const acceptNow: readonly DemoAct[] = [...accept, { press: "problem.accept.confirm" }];
const look: DemoAct = { press: "staff.lost.look" };
const closing: readonly DemoAct[] = [
  { write: "The phone was destroyed before it sent these." },
  { press: "problem.decide.next" },
];

const acts: Partial<Record<OneState, readonly DemoAct[]>> = {
  nothingChosen: [{ press: "problem.decide.next" }],
  secretNote: [
    { choose: "problem.decide.rejected" },
    { write: "Called them on 0700 000 412." },
    { press: "problem.decide.next" },
  ],
  acceptAsk: accept,
  rejectAsk: [
    { choose: "problem.decide.rejected" },
    { write: NOTE },
    { press: "problem.decide.next" },
  ],
  answerLost: acceptNow,
  lostSame: [...acceptNow, look],
  lostMoved: [...acceptNow, look],
  lostStill: [...acceptNow, look],
  decidedFirst: acceptNow,
  holderMoved: acceptNow,
  changed: acceptNow,
  rightsGone: acceptNow,
  signInAgain: acceptNow,
  broken: acceptNow,
  riderNumbers: [{ press: "calls.show" }, { press: "calls.parcels.show" }],
  riderFound: [{ press: "calls.show" }],
  leftParcels: [{ press: "calls.parcels.show" }],
  answerMissing: [{ write: NOTE }, { press: "problem.decide.next" }],
  recordUnchanged: [
    { choose: "problem.answer.our_mistake" },
    { write: NOTE },
    { press: "problem.decide.next" },
    { press: "problem.note.confirm" },
  ],
  handOverAsk: [{ press: "handOn.give" }],
  gapAsk: closing,
  gapYoung: [...closing, { press: "problem.gap.confirm" }],
};
const nothing: readonly DemoAct[] = [];

function onePort(state: OneState): ProblemsPort {
  let now = shown(state);
  let isDown = false;
  const decide = async (next: Partial<ProblemDetails>) => {
    const moved = { ...now, version: now.version + 1 };
    if (state === "lostMoved" || state === "decidedFirst") {
      now = { ...moved, status: "resolved", settled };
    }
    if (state === "changed") now = { ...moved, status: "escalated" };
    if (state === "lostStill") {
      isDown = true;
      throw noAnswer();
    }
    await decisionIn(state, {
      decidedFirst: "exception_resolved",
      holderMoved: "holder_moved_on",
      gapYoung: "gap_too_young",
      recordUnchanged: "record_unchanged",
    });
    now = { ...moved, ...next };
  };
  return {
    list: () => Promise.reject(noAnswer()),
    load: () => {
      if (isDown) return Promise.reject(noAnswer());
      if (state === "notThere") return Promise.reject(refusal(404, "not_found"));
      return answerFor(state, null).then(() => now);
    },
    whomToCall: () =>
      state === "riderFound"
        ? Promise.reject(refusal(404, "not_found"))
        : Promise.resolve([
            { who: "RIDER", name: "Brian Mutiso", phone: "+254700000318" },
            { who: "NAMED_PERSON", name: "Ruth Mutiso", phone: "+254700000127" },
            { who: "CARRIER", name: "Mwendo Carriers", phone: null },
            { who: "EMERGENCY", name: null, phone: "999" },
          ]),
    parcelsOf: () =>
      Promise.resolve({
        parcels: [
          { id: PARCEL, trackingNumber: "4820991763414", status: "IN_TRANSIT" },
          { id: id("4821a702"), trackingNumber: "4820991763421", status: "RETURNING" },
        ],
        hasMore: false,
      }),
    colleagues: () =>
      Promise.resolve([
        { id: ME, name: "Mercy Njoki", tasks: 4 },
        { id: COLLEAGUE, name: "Paul Gitonga", tasks: 2 },
        { id: id("b1000005"), name: "Ruth Wambui", tasks: 0 },
      ]),
    handOver: ({ to }) => decide({ status: "in_review", reviewerId: to }),
    putDown: () => decide({ status: "open", reviewerId: null }),
    take: () => decide({ status: "in_review", reviewerId: ME }),
    passUp: () => decide({ status: "escalated" }),
    settle: ({ ruling, reason }) =>
      decide({
        status: "resolved",
        settled: { ruling, reason, by: ME, byName: null, at: DEMO_NOW },
      }),
    askSecond: () => decide({ second: { id: id("00000009"), isApproved: false } }),
    closeGap: ({ reason }) =>
      decide({
        status: "resolved",
        settled: { ruling: "noted", reason, by: ME, byName: null, at: DEMO_NOW },
      }),
  };
}

function OneScreen(props: DemoScreenProps<OneState>) {
  const { state } = props;
  const port = useMemo(() => onePort(state), [state]);
  useActs(acts[state] ?? nothing);
  return (
    <StaffDemo
      {...props}
      without={state === "readOnly" ? ["custody_exceptions.resolve", "device_events.review"] : []}
    >
      <ProblemPage port={port} problemId={details.id} />
    </StaffDemo>
  );
}

export const problemScreen = demoScreen({
  label: "demo.screen.problem",
  menuPage: "problems",
  person: "support",
  states: oneStates,
  Screen: OneScreen,
});
