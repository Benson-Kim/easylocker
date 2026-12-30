"use client";

import { useMemo, useState } from "react";

import type { Seller, SellerDetails, SellersPort, SellerStatus } from "../../sellers/port";
import { SellerList } from "../../sellers/SellerList";
import { SellerPage } from "../../sellers/SellerPage";
import { answerFor, noAnswer, refusal } from "../outcomes";
import { DEMO_NOW } from "../sampleData";
import { kes } from "../sampleParcels";
import { demoScreen, type DemoScreenProps } from "../screens/types";
import { COLLEAGUE, decisionIn, type DemoAct, ME, StaffDemo, useActs } from "./StaffDemo";
import { DAY, demoId, HOUR } from "./story";

const savanna: Seller = {
  id: demoId("5e110001"),
  version: 1,
  name: "Savanna Soaps",
  shortName: "SLR-0117",
  isBusiness: true,
  status: "pending",
  registeredAt: DEMO_NOW - 23 * HOUR,
};
const sellers: readonly Seller[] = [
  savanna,
  {
    ...savanna,
    id: demoId("5e110002"),
    name: "Kilele Home Goods",
    shortName: "SLR-0118",
    registeredAt: DEMO_NOW - 20 * HOUR,
  },
  {
    ...savanna,
    id: demoId("5e110003"),
    name: "Mto Books",
    shortName: "SLR-0119",
    isBusiness: false,
    registeredAt: DEMO_NOW - 3 * HOUR,
  },
  {
    ...savanna,
    id: demoId("5e110004"),
    name: "Njeri Fabrics",
    shortName: "SLR-0004",
    status: "active",
    registeredAt: DEMO_NOW - 70 * DAY,
  },
];

const details: SellerDetails = {
  ...savanna,
  asOf: DEMO_NOW,
  country: "KE",
  phone: "+254700000733",
  email: "hello@savanna.example",
  address: "Biashara Street, Nakuru",
  taxNumber: "••••••84K",
  isTaxNumberChecked: false,
  papers: [
    {
      id: demoId("d0c00001"),
      version: 1,
      kind: "kyc",
      isPicture: true,
      sizeKb: 420,
      answer: "pending",
      answeredBy: null,
      endsOn: null,
      sentAt: DEMO_NOW - 22 * HOUR,
    },
    {
      id: demoId("d0c00002"),
      version: 2,
      kind: "permit",
      isPicture: false,
      sizeKb: 96,
      answer: "accepted",
      answeredBy: COLLEAGUE,
      endsOn: "2027-12-31",
      sentAt: DEMO_NOW - 22 * HOUR,
    },
  ],
  decisions: [],
  limits: { parcelsPerDay: 10, mostValue: kes(10_000) },
};
const approvedBefore = {
  decision: "approved",
  reason: "Saw the certificate and the permit at the hub.",
  by: ME,
  at: DEMO_NOW - 40 * DAY,
} as const;

const listStates = {
  ready: { label: "demo.state.ready" },
  manyPages: { label: "demo.state.manyPages" },
  loading: { label: "demo.state.loading" },
  empty: { label: "demo.state.empty" },
  error: { label: "demo.state.error" },
  noPermission: { label: "demo.state.noPermission" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
} as const;

function ListScreen(props: DemoScreenProps<keyof typeof listStates>) {
  const { state } = props;
  const [status, setStatus] = useState<SellerStatus>("pending");
  const port = useMemo(() => {
    const found: Pick<SellersPort, "list"> = {
      list: async (wanted) => {
        await answerFor(state, null);
        return {
          asOf: DEMO_NOW,
          sellers: state === "empty" ? [] : sellers.filter((one) => one.status === wanted),
          nextCursor: state === "manyPages" ? "next" : null,
        };
      },
    };
    return found as SellersPort;
  }, [state]);
  return (
    <StaffDemo {...props}>
      <SellerList port={port} status={status} onStatus={setStatus} />
    </StaffDemo>
  );
}

export const sellersScreen = demoScreen({
  label: "demo.screen.sellers",
  menuPage: "sellers",
  person: "operations",
  states: listStates,
  Screen: ListScreen,
});

const oneStates = {
  pending: { label: "demo.staff.pending" },
  noPapers: { label: "demo.staff.noPapers" },
  activeSeller: { label: "demo.staff.activeSeller" },
  suspendedSeller: { label: "demo.staff.suspendedSeller" },
  closedSeller: { label: "demo.staff.closedSeller" },
  sellerApproveAsk: { label: "demo.staff.sellerApproveAsk" },
  sellerApproved: { label: "demo.staff.sellerApproved" },
  taxTwice: { label: "demo.staff.taxTwice" },
  ownBusiness: { label: "demo.staff.ownBusiness" },
  suspendAsk: { label: "demo.staff.suspendAsk" },
  reinstateAsk: { label: "demo.staff.reinstateAsk" },
  paperAsk: { label: "demo.staff.paperAsk" },
  paperUnseen: { label: "demo.staff.paperUnseen" },
  decidedFirst: { label: "demo.staff.decidedFirst" },
  answerLost: { label: "demo.staff.answerLost" },
  readOnly: { label: "demo.staff.readOnly" },
  notThere: { label: "demo.staff.notThere" },
  loading: { label: "demo.state.loading" },
  error: { label: "demo.state.error" },
  offline: { label: "demo.state.offline", sync: "offlineEmpty" },
  stale: { label: "demo.state.stale" },
} as const;
type OneState = keyof typeof oneStates;

function shown(state: OneState): SellerDetails {
  const active = {
    ...details,
    version: 4,
    status: "active",
    isTaxNumberChecked: true,
    decisions: [approvedBefore],
  } as const;
  switch (state) {
    case "noPapers":
      return { ...details, papers: [], taxNumber: null, email: null, address: null };
    case "activeSeller":
    case "suspendAsk":
      return active;
    case "suspendedSeller":
    case "reinstateAsk":
      return {
        ...active,
        status: "suspended",
        isTaxNumberChecked: false,
        decisions: [
          {
            decision: "suspended",
            reason: "Sent goods we do not carry, twice.",
            by: COLLEAGUE,
            at: DEMO_NOW - 2 * DAY,
          },
          approvedBefore,
        ],
      };
    case "closedSeller":
      return { ...details, status: "closed", taxNumber: null };
    case "stale":
      return { ...details, asOf: DEMO_NOW - 3 * HOUR };
    default:
      return details;
  }
}

const WHY = "Saw the certificate and the tax paper at the hub on 23 December.";
const approving: readonly DemoAct[] = [{ write: WHY }, { press: "seller.approve" }];
const approved: readonly DemoAct[] = [...approving, { press: "seller.approve" }];
const acts: Partial<Record<OneState, readonly DemoAct[]>> = {
  sellerApproveAsk: approving,
  sellerApproved: approved,
  taxTwice: approved,
  ownBusiness: approved,
  decidedFirst: approved,
  answerLost: approved,
  suspendAsk: [{ write: "Sent goods we do not carry, twice." }, { press: "seller.suspend" }],
  reinstateAsk: [{ write: "Agreed to the list of goods." }, { press: "seller.reinstate" }],
  paperAsk: [{ press: "seller.paper.accept" }, { choose: "seller.paper.seen" }],
  paperUnseen: [{ press: "seller.paper.accept" }, { press: "seller.paper.accept" }],
};
const nothing: readonly DemoAct[] = [];

function onePort(state: OneState): SellersPort {
  let now = shown(state);
  return {
    list: () => Promise.reject(noAnswer()),
    load: () =>
      state === "notThere"
        ? Promise.reject(refusal(404, "not_found"))
        : answerFor(state, null).then(() => now),
    decide: async ({ reason }) => {
      const done = {
        ...now,
        version: now.version + 1,
        status: "active",
        decisions: [{ ...approvedBefore, reason, at: DEMO_NOW }],
      } as const;
      if (state === "decidedFirst") {
        now = { ...done, decisions: [{ ...approvedBefore, by: COLLEAGUE, at: DEMO_NOW }] };
      }
      await decisionIn(state, {
        taxTwice: "tax_number_in_use",
        ownBusiness: "own_organisation",
        decidedFirst: "not_possible_in_this_state",
      });
      now = done;
    },
    answerPaper: () => Promise.resolve(null),
  };
}

function OneScreen(props: DemoScreenProps<OneState>) {
  const { state } = props;
  const port = useMemo(() => onePort(state), [state]);
  useActs(acts[state] ?? nothing);
  return (
    <StaffDemo {...props} without={state === "readOnly" ? ["organisations.review"] : []}>
      <SellerPage port={port} sellerId={savanna.id} />
    </StaffDemo>
  );
}

export const sellerScreen = demoScreen({
  label: "demo.screen.seller",
  menuPage: "sellers",
  person: "operations",
  states: oneStates,
  Screen: OneScreen,
});
