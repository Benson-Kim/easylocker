"use client";

import "../../../lib/i18n/holders";

import { useMemo } from "react";

import { Find } from "../../find/Find";
import type { ParcelListPort } from "../../parcels/port";
import { StaffParcel } from "../../staff-parcel/StaffParcel";
import type { ParcelStory, StaffParcelPort } from "../../staff-parcel/port";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "../screens/types";
import { decisionIn, type DemoAct, StaffDemo, useActs } from "./StaffDemo";
import {
  byOurWord,
  code,
  DAY,
  demoId,
  disagreeing,
  HOUR,
  MINUTE,
  parcel,
  PARCEL_ID,
  readContact,
  SAMPLE_NUMBER,
  story,
} from "./story";

const nothing: readonly DemoAct[] = [];

const findStates = {
  beforeSearch: { label: "demo.staff.beforeSearch" },
  byPhone: { label: "demo.staff.byPhone" },
  mistyped: { label: "demo.staff.mistyped" },
  nothingTracking: { label: "demo.staff.nothingTracking" },
  nothingName: { label: "demo.staff.nothingName" },
  manyPages: { label: "demo.state.manyPages" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  manyParcels: { label: "demo.staff.manyParcels" },
  unreachable: { label: "demo.state.unreachable" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
} as const;
type FindState = keyof typeof findStates;

const typed: Partial<Record<FindState, string>> = {
  byPhone: "0412",
  mistyped: "6923 2321 24057",
  nothingTracking: "6997 9572 02233",
  nothingName: "Wanjuki",
  manyPages: "Achieng",
  loading: "Achieng",
  error: "Achieng",
  unreachable: "Achieng",
};

function FindScreen(props: DemoScreenProps<FindState>) {
  const { state } = props;
  const port = useMemo<ParcelListPort>(
    () => ({
      load: async () => {
        await answerFor(state, null);
        const one = {
          id: PARCEL_ID,
          trackingNumber: SAMPLE_NUMBER,
          recipientName: "Achieng Odhiambo",
          destination: { kind: "point", place: "Nakuru" },
          status: "AT_POINT",
          deliveryUnconfirmed: false,
          payOnDelivery: null,
          payOnDeliveryStatus: null,
          bookedAt: DEMO_NOW - 2 * DAY,
        } as const;
        const found = [
          one,
          {
            ...one,
            id: demoId("30344799"),
            trackingNumber: "3034479935436",
            status: "DELIVERED",
            destination: { kind: "door", place: null } as const,
            bookedAt: DEMO_NOW - 26 * DAY,
          },
        ];
        return {
          asOf: DEMO_NOW,
          parcels: state === "nothingTracking" || state === "nothingName" ? [] : found,
          nextCursor: state === "manyPages" ? "next" : null,
        };
      },
    }),
    [state],
  );
  return (
    <StaffDemo {...props}>
      <Find port={port} asked={typed[state] ?? ""} />
    </StaffDemo>
  );
}

export const findScreen = demoScreen({
  label: "demo.screen.find",
  menuPage: "parcels",
  person: "support",
  states: findStates,
  Screen: FindScreen,
});

const parcelStates = {
  ready: { label: "demo.state.ready" },
  numberShown: { label: "demo.staff.numberShown" },
  numberTooMany: { label: "demo.staff.numberTooMany" },
  disagree: { label: "demo.staff.disagree" },
  unconfirmed: { label: "demo.state.unconfirmed" },
  noHandoffs: { label: "demo.staff.noHandoffs" },
  longStory: { label: "demo.staff.longStory" },
  delivered: { label: "demo.staff.delivered" },
  ourWord: { label: "demo.staff.ourWord" },
  ourWordAsk: { label: "demo.staff.ourWordAsk" },
  ourWordDenied: { label: "demo.staff.recipientDenies" },
  locked: { label: "demo.staff.locked" },
  partUnread: { label: "demo.staff.partUnread" },
  againAsk: { label: "demo.staff.againAsk" },
  againDone: { label: "demo.staff.againDone" },
  againLost: { label: "demo.staff.againLost" },
  newCodeAsk: { label: "demo.staff.newCodeAsk" },
  newCodeDone: { label: "demo.staff.newCodeDone" },
  checkPerson: { label: "demo.staff.checkPerson" },
  needsTwo: { label: "demo.staff.needsTwo" },
  askTwo: { label: "demo.staff.askTwo" },
  asked: { label: "demo.staff.asked" },
  approvedCode: { label: "demo.staff.approvedCode" },
  lostSame: { label: "demo.staff.lostSame" },
  takeInAsk: { label: "demo.staff.takeInAsk" },
  sendBackCan: { label: "demo.staff.sendBackCan" },
  sendBackAsk: { label: "demo.staff.sendBackAsk" },
  sendBackPaid: { label: "demo.staff.sendBackPaid" },
  sendBackDone: { label: "demo.staff.sendBackDone" },
  sendBackAwaited: { label: "demo.staff.sendBackAwaited" },
  sendBackNotYet: { label: "demo.staff.sendBackNotYet" },
  readOnly: { label: "demo.staff.readOnly" },
  notThere: { label: "demo.staff.notThere" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  manyParcels: { label: "demo.staff.manyParcels" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type ParcelState = keyof typeof parcelStates;

const newCode: readonly DemoAct[] = [
  { press: "story.replace" },
  { choose: "story.replace.reason.locked_out" },
];
const makeIt: readonly DemoAct[] = [
  ...newCode,
  { choose: "story.replace.checked" },
  { press: "story.replace.confirm" },
];
const again: readonly DemoAct[] = [{ press: "story.again" }, { choose: "story.again.reason.lost" }];
const askTwo: readonly DemoAct[] = [
  ...makeIt,
  { press: "story.ask.confirm" },
  { write: "Two messages were mixed up. Called back on the number of the booking." },
];

const sendBack: readonly DemoAct[] = [
  { press: "sendBack.open" },
  { choose: "sendBack.reason.PLACE_CLOSES" },
];
const sentBack: readonly DemoAct[] = [...sendBack, { press: "sendBack.confirm" }];

const acts: Partial<Record<ParcelState, readonly DemoAct[]>> = {
  ourWordAsk: [{ press: "ourWord.never" }],
  numberShown: [{ press: "phone.show" }],
  numberTooMany: [{ press: "phone.show" }],
  againAsk: again,
  againDone: [...again, { press: "story.again.confirm" }],
  againLost: [...again, { press: "story.again.confirm" }],
  newCodeAsk: newCode,
  newCodeDone: makeIt,
  checkPerson: [...newCode, { press: "story.replace.confirm" }],
  needsTwo: makeIt,
  askTwo,
  asked: [...askTwo, { press: "story.ask.confirm" }],
  approvedCode: newCode,
  lostSame: [...makeIt, { press: "staff.lost.look" }],
  sendBackAsk: sendBack,
  sendBackPaid: sendBack,
  sendBackDone: sentBack,
  sendBackAwaited: sentBack,
  takeInAsk: [{ press: "story.takeIn" }, { write: "The shop closed and the number is off." }],
};

const expired = {
  ...parcel,
  status: "EXPIRED",
  pickupDeadline: DEMO_NOW - 5 * HOUR,
  canRequestReturn: true,
} as const;

function shown(state: ParcelState): ParcelStory {
  const last = parcel.handoffs.at(-1);
  switch (state) {
    case "disagree":
      return disagreeing;
    case "unconfirmed":
      return {
        ...story,
        parcel: {
          ...parcel,
          deadlinePausedSince: DEMO_NOW - 20 * MINUTE,
          handoffs: parcel.handoffs.map((one) =>
            one === last
              ? { ...one, isUnconfirmed: true, isOnPaper: true, recordedAt: DEMO_NOW - HOUR }
              : one,
          ),
        },
      };
    case "noHandoffs":
      return {
        ...story,
        parcel: { ...parcel, status: "READY", handoffs: [], pickupDeadline: null },
        codes: { items: [], hasMore: false },
      };
    case "longStory":
      return {
        ...story,
        parcel: {
          ...parcel,
          hasEarlierHandoffs: true,
          handoffs: Array.from({ length: 100 }, (_, index) => {
            const at = DEMO_NOW - (100 - index) * 5 * HOUR;
            const base = parcel.handoffs[index % 2] ?? parcel.handoffs[0];
            if (!base) throw new Error("The sample parcel has hand-offs");
            return { ...base, movement: "TRANSFER", occurredAt: at, recordedAt: at };
          }),
        },
        codes: story.codes && { ...story.codes, hasMore: true },
      };
    case "delivered":
      return {
        ...story,
        parcel: { ...parcel, status: "DELIVERED", pickupDeadline: null },
        codes: { items: [{ ...code, status: "consumed" }], hasMore: false },
      };
    case "ourWord":
    case "ourWordAsk":
    case "ourWordDenied":
      return {
        ...story,
        parcel: { ...parcel, status: "DELIVERED", pickupDeadline: null },
        codes: { items: [], hasMore: false },
        ourWord:
          state === "ourWordDenied"
            ? { ...byOurWord, said: "on_the_page", saidAt: DEMO_NOW - HOUR }
            : byOurWord,
      };
    case "locked":
      return {
        ...story,
        codes: { items: [{ ...code, status: "locked", wrongTries: 5 }], hasMore: false },
      };
    case "partUnread":
      return { ...story, codes: null, problems: null };
    case "takeInAsk":
      return { ...story, parcel: { ...parcel, status: "RETURNING", pickupDeadline: null } };
    case "sendBackCan":
    case "sendBackAsk":
    case "sendBackDone":
    case "sendBackAwaited":
      return { ...story, parcel: expired };
    case "sendBackPaid":
      return {
        ...story,
        parcel: {
          ...expired,
          payOnDelivery: { minor: 250_000, currency: "KES" },
          payOnDeliveryStatus: "CONFIRMED",
        },
      };
    case "stale":
      return { ...story, asOf: DEMO_NOW - 3 * HOUR };
    default:
      return story;
  }
}

function parcelPort(state: ParcelState): StaffParcelPort {
  let now = shown(state);
  return {
    load: () =>
      state === "notThere"
        ? Promise.reject(refusal(404, "not_found"))
        : answerFor(state, null).then(() => now),
    contact: () =>
      state === "numberTooMany"
        ? Promise.reject(refusal(429, "too_many_parcels", { retryAt: DEMO_NOW + 25 * MINUTE }))
        : readContact(),
    sendAgain: () => (state === "againLost" ? Promise.reject(noAnswer()) : Promise.resolve(null)),
    replace: async () => {
      await decisionIn(state, {
        checkPerson: "too_many_codes",
        needsTwo: "two_people_needed",
        askTwo: "two_people_needed",
        asked: "two_people_needed",
      });
      now = {
        ...now,
        codes: {
          items: [
            {
              ...code,
              id: demoId("c0de0003"),
              version: 1,
              turn: 3,
              wrongTries: 0,
              madeAt: DEMO_NOW,
            },
            { ...code, status: "revoked", version: 4, isReplaced: true },
          ],
          hasMore: false,
        },
      };
      return null;
    },
    sendBack: async () => {
      await decisionIn(state, { sendBackAwaited: "answer_awaited" });
      now = {
        ...now,
        version: 8,
        parcel: { ...parcel, status: "RETURNING", pickupDeadline: null },
      };
      return null;
    },
    neverGotIt: () => {
      now = {
        ...now,
        ourWord: { ...byOurWord, said: "by_calling", saidAt: DEMO_NOW },
      };
      return Promise.resolve(null);
    },
    askSecond: () => Promise.resolve({ approvalId: demoId("a9900001") }),
  };
}

function ParcelScreen(props: DemoScreenProps<ParcelState>) {
  const { state } = props;
  const port = useMemo(() => parcelPort(state), [state]);
  useActs(acts[state] ?? nothing);
  return (
    <StaffDemo {...props} without={state === "readOnly" ? ["access_grants.manage"] : []}>
      <StaffParcel
        port={port}
        parcelId={PARCEL_ID}
        approvalId={state === "approvedCode" ? demoId("a9900001") : null}
      />
    </StaffDemo>
  );
}

export const staffParcelScreen = demoScreen({
  label: "demo.screen.staffParcel",
  menuPage: "parcels",
  person: "operations",
  states: parcelStates,
  Screen: ParcelScreen,
});
