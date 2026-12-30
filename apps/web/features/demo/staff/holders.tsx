"use client";

import "../../../lib/i18n/holders";

import { useMemo } from "react";

import { CorrectHolder } from "../../holders/CorrectHolder";
import { GiveToRider } from "../../holders/GiveToRider";
import type { Choice, HolderFacts, HoldersPort } from "../../holders/port";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { demoScreen, type DemoScreenProps } from "../screens/types";
import { decisionIn, type DemoAct, ME, StaffDemo, useActs } from "./StaffDemo";
import {
  byOurWord,
  demoId,
  disagreeing,
  HOUR,
  parcel,
  PARCEL_ID,
  readContact,
  story,
} from "./story";

const place = (id: string, name: string, detail = name): Choice => ({
  id: demoId(id),
  name,
  detail,
  phoneEnd: null,
});
const rider = (id: string, name: string, detail: string, phoneEnd: string): Choice => ({
  id: demoId(id),
  name,
  detail,
  phoneEnd,
});
const CARRIER = "Mwendo Carriers";
const riders = [
  rider("d0000001", "Brian Mutiso", CARRIER, "431"),
  { ...rider("d0000002", "Faith Akinyi", "Mfano Parcels", "455"), canFetchCodes: false },
  rider("d0000003", "Kevin Otieno", CARRIER, "977"),
  rider("d0000004", "Kevin Otieno", CARRIER, "520"),
];
const base: HolderFacts = {
  asOf: DEMO_NOW,
  version: 7,
  story,
  places: [place("7e0f3a11", "Nakuru"), place("7e0f3a12", "Nakuru Bus Park", "Nakuru")],
  hasEveryPlace: false,
  sellerId: demoId("5e110001"),
  riders,
  waiting: [],
};
const nothing: readonly DemoAct[] = [];

const correctStates = {
  ready: { label: "demo.state.ready" },
  holderPlace: { label: "demo.staff.holderPlace" },
  holderRider: { label: "demo.staff.holderRider" },
  holderRiderPhone: { label: "demo.staff.holderRiderPhone" },
  holderBuyer: { label: "demo.staff.holderBuyer" },
  holderPayOpen: { label: "demo.staff.holderPayOpen" },
  holderEveryPlace: { label: "demo.staff.holderEveryPlace" },
  holderNoPlace: { label: "demo.staff.holderNoPlace" },
  holderMissing: { label: "demo.staff.holderMissing" },
  holderFuture: { label: "demo.staff.holderFuture" },
  holderAsk: { label: "demo.staff.holderAsk" },
  holderBeforeLast: { label: "demo.staff.holderBeforeLast" },
  holderRight: { label: "demo.staff.holderRight" },
  holderWaiting: { label: "demo.staff.holderWaiting" },
  holderAgreed: { label: "demo.staff.holderAgreed" },
  holderProblem: { label: "demo.staff.holderProblem" },
  holderOwn: { label: "demo.staff.holderOwn" },
  holderUnread: { label: "demo.staff.partUnread" },
  holderEnded: { label: "demo.staff.delivered" },
  holderCare: { label: "demo.staff.holderCare" },
  stillThere: { label: "demo.staff.stillThere" },
  answerLost: { label: "demo.staff.answerLost" },
  readOnly: { label: "demo.staff.readOnly" },
  notThere: { label: "demo.staff.notThere" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  manyParcels: { label: "demo.staff.manyParcels" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type CorrectState = keyof typeof correctStates;

const toPlace: readonly DemoAct[] = [
  { choose: "holder.kind.LOCATION" },
  { pick: "holder.place", line: "Nakuru Bus Park" },
];
const toRider: readonly DemoAct[] = [
  { choose: "holder.kind.RIDER" },
  { pick: "holder.rider", line: "Brian Mutiso" },
];
const toBuyer: readonly DemoAct[] = [{ choose: "holder.kind.RECIPIENT" }];
const known = (day: string): readonly DemoAct[] => [
  { fillLast: "date", with: day },
  { fillLast: "time", with: "09:30" },
  { choose: "holder.how.COUNTED" },
  { write: "Mary at the bus park read the label to me. Nakuru has an empty shelf." },
  { press: "staff.save" },
];
const asked = [...toPlace, ...known("2026-12-23")];
const correctActs: Partial<Record<CorrectState, readonly DemoAct[]>> = {
  holderPlace: toPlace,
  holderRider: toRider,
  holderRiderPhone: [
    { choose: "holder.kind.RIDER" },
    { pick: "holder.rider", line: "Faith Akinyi" },
  ],
  holderBuyer: toBuyer,
  holderPayOpen: toBuyer,
  holderEveryPlace: toPlace,
  holderNoPlace: [{ choose: "holder.kind.LOCATION" }],
  holderMissing: [...toBuyer, { press: "staff.save" }],
  holderFuture: [...toPlace, ...known("2027-01-01")],
  holderAsk: asked,
  holderBeforeLast: [...toPlace, ...known("2026-12-22")],
  holderRight: [...asked, { press: "setting.ask" }],
  holderOwn: [{ choose: "holder.kind.RIDER" }],
  holderUnread: [{ choose: "holder.kind.RIDER" }],
  answerLost: [...asked, { press: "setting.ask" }],
};

function correctFacts(state: CorrectState): HolderFacts {
  const waiting = { approvalId: demoId("a9900031"), isAgreed: state === "holderAgreed" };
  const last = parcel.handoffs.at(-1);
  switch (state) {
    case "holderPayOpen":
      return {
        ...base,
        story: {
          ...story,
          parcel: {
            ...parcel,
            payOnDelivery: { minor: 250_000, currency: "KES" },
            payOnDeliveryStatus: "EXPECTED",
          },
        },
      };
    case "holderEveryPlace":
      return {
        ...base,
        hasEveryPlace: true,
        places: [...base.places, place("7e0f3a13", "Nyeri Highland", "Nyeri")],
      };
    case "holderNoPlace":
      return { ...base, places: [], sellerId: null };
    case "holderWaiting":
    case "holderAgreed":
      return { ...base, waiting: [waiting] };
    case "holderProblem":
      return { ...base, story: disagreeing };
    case "holderOwn":
      return {
        ...base,
        riders: [...riders, { id: ME, name: "Amina Juma", detail: CARRIER, phoneEnd: null }],
      };
    case "holderUnread":
      return { ...base, riders: null, waiting: null };
    case "holderEnded":
      return { ...base, story: { ...story, parcel: { ...parcel, status: "DELIVERED" } } };
    case "stillThere":
      return {
        ...base,
        story: {
          ...story,
          parcel: { ...parcel, status: "DELIVERED" },
          ourWord: { ...byOurWord, said: "by_calling", saidAt: DEMO_NOW - HOUR },
        },
      };
    case "holderCare":
      return {
        ...base,
        story: {
          ...story,
          parcel: {
            ...parcel,
            status: "IN_CUSTODY",
            handoffs: last
              ? [
                  ...parcel.handoffs,
                  {
                    ...last,
                    movement: "TAKE_CUSTODY",
                    from: last.to,
                    to: { kind: "OPERATOR", organisation: null, person: null, place: null },
                  },
                ]
              : [],
          },
        },
      };
    case "stale":
      return { ...base, asOf: DEMO_NOW - 3 * HOUR };
    default:
      return base;
  }
}

const rejects = () => Promise.reject(noAnswer());

function CorrectScreen(props: DemoScreenProps<CorrectState>) {
  const { state } = props;
  const port = useMemo<HoldersPort>(
    () => ({
      forCorrection: () =>
        state === "notThere"
          ? Promise.reject(refusal(404, "not_found"))
          : answerFor(state, null).then(() => correctFacts(state)),
      forRider: rejects,
      contact: readContact,
      write: async () => {
        await decisionIn(state, { holderRight: "holder_is_right" });
        return { approvalId: demoId("a9900031") };
      },
      giveToRider: rejects,
    }),
    [state],
  );
  useActs(correctActs[state] ?? nothing);
  return (
    <StaffDemo {...props} without={state === "readOnly" ? ["custody_exceptions.resolve"] : []}>
      <CorrectHolder port={port} parcelId={PARCEL_ID} onAsked={() => undefined} />
    </StaffDemo>
  );
}

export const correctHolderScreen = demoScreen({
  label: "demo.screen.correctHolder",
  menuPage: "parcels",
  person: "support",
  states: correctStates,
  Screen: CorrectScreen,
});

const giveStates = {
  ready: { label: "demo.state.ready" },
  riderAsk: { label: "demo.staff.riderAsk" },
  riderPhone: { label: "demo.staff.holderRiderPhone" },
  riderDone: { label: "demo.staff.riderDone" },
  riderNoLeg: { label: "demo.staff.riderNoLeg" },
  riderNotNow: { label: "demo.staff.riderNotNow" },
  riderNobody: { label: "demo.staff.riderNobody" },
  answerLost: { label: "demo.staff.answerLost" },
  readOnly: { label: "demo.staff.readOnly" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
} as const;
type GiveState = keyof typeof giveStates;

const give: readonly DemoAct[] = [
  { pick: "holder.kind.RIDER", line: "Brian Mutiso" },
  { press: "staff.save" },
];
const given: readonly DemoAct[] = [...give, { press: "rider.ask.confirm" }];
const giveActs: Partial<Record<GiveState, readonly DemoAct[]>> = {
  riderAsk: give,
  riderPhone: [{ pick: "holder.kind.RIDER", line: "Faith Akinyi" }, { press: "staff.save" }],
  riderDone: given,
  riderNoLeg: given,
  answerLost: given,
};

function GiveScreen(props: DemoScreenProps<GiveState>) {
  const { state } = props;
  const port = useMemo<HoldersPort>(() => {
    const status = state === "riderNotNow" ? "AT_POINT" : "RETURNING";
    const facts = {
      ...base,
      story: { ...story, parcel: { ...parcel, status, pickupDeadline: null } },
      riders: state === "riderNobody" ? [] : riders,
    } as const;
    return {
      forCorrection: rejects,
      forRider: () => answerFor(state, null).then(() => facts),
      write: rejects,
      contact: readContact,
      giveToRider: () => decisionIn(state, { riderNoLeg: "no_leg_to_give" }),
    };
  }, [state]);
  useActs(giveActs[state] ?? nothing);
  return (
    <StaffDemo {...props} without={state === "readOnly" ? ["parcels.dispatch"] : []}>
      <GiveToRider port={port} parcelId={PARCEL_ID} />
    </StaffDemo>
  );
}

export const giveToRiderScreen = demoScreen({
  label: "demo.screen.giveToRider",
  menuPage: "parcels",
  person: "operations",
  states: giveStates,
  Screen: GiveScreen,
});
