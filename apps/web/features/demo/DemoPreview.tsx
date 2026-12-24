"use client";

import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";

import { HrefProvider } from "../../components/RouteLink";
import { ClockProvider } from "../../lib/clock/ClockProvider";
import { canOpen, menuFor } from "../../lib/navigation/menu";
import { BookingConflict } from "../booking-edit/BookingConflict";
import { noFilters } from "../parcels/model";
import { ParcelList } from "../parcels/ParcelList";
import { PaymentStatus } from "../payment/PaymentStatus";
import { AppShell } from "../shell/AppShell";
import { currentOrganisation } from "../shell/model";
import { NoPermission } from "../shell/NoPermission";
import { DemoSignedOut } from "./DemoSignedOut";
import { NotBuilt } from "./NotBuilt";
import { sampleParcelList, samplePaymentStatus } from "./sampleAdapters";
import {
  demoClock,
  sampleEdit,
  sampleEditedParcel,
  samplePayment,
  sampleSession,
  sampleSync,
  sampleUnsent,
} from "./sampleData";
import { type Scenario, scenarios } from "./scenarios";
import {
  type DemoSelection,
  parseSelection,
  previewHref,
  type QueryValues,
  resolveInPreview,
} from "./selection";

function Crash(): never {
  throw new Error("Demo of a page that stops working");
}

function DemoPage({ selection }: { selection: DemoSelection }) {
  const { place } = selection;
  const scenario: Scenario = scenarios[selection.scenario];
  const session = sampleSession(selection.person, selection.organisation);
  const organisation = currentOrganisation(session);
  const page = place === null || place === "booking" || place === "signedOut" ? null : place;
  const [filters, setFilters] = useState(noFilters);
  const port = useMemo(() => sampleParcelList(scenario.list), [scenario.list]);

  const refusedPage =
    page && !canOpen(page, organisation.permissions)
      ? page
      : place === null && scenario.content === "noPermission"
        ? scenario.menuPage
        : null;
  if (refusedPage) {
    const goTo = menuFor(organisation.permissions).all.find((id) => id !== refusedPage) ?? null;
    return <NoPermission page={refusedPage} organisationName={organisation.name} goTo={goTo} />;
  }
  if (place === "booking") return <NotBuilt page="demo.page.booking" />;
  if (page && page !== "parcels") return <NotBuilt page={`nav.${page}`} />;
  if (place === null) {
    if (scenario.content === "crash") return <Crash />;
    if (scenario.content === "payment") {
      return <PaymentStatus port={samplePaymentStatus} initial={samplePayment} />;
    }
    if (scenario.content === "bookingConflict") {
      return <BookingConflict {...sampleEditedParcel} edit={sampleEdit} />;
    }
  }
  return (
    <ParcelList
      port={port}
      unsent={sampleUnsent[scenario.unsent]}
      online={sampleSync[scenario.sync].online}
      filters={filters}
      onFilter={setFilters}
      canBook={canOpen("book", organisation.permissions)}
    />
  );
}

export function DemoPreview({ query }: { query: QueryValues }) {
  const router = useRouter();
  const selection = parseSelection(query);
  const scenario: Scenario = scenarios[selection.scenario];
  const { place } = selection;
  if (place === "signedOut") {
    return <DemoSignedOut again={previewHref({ ...selection, scenario: "ready", place: null })} />;
  }
  const go = (change: Partial<DemoSelection>) =>
    router.push(previewHref({ ...selection, ...change }));
  const here = previewHref(selection);
  return (
    <ClockProvider clock={demoClock}>
      <HrefProvider resolve={(path) => resolveInPreview(selection, path)}>
        <AppShell
          key={here}
          session={sampleSession(selection.person, selection.organisation)}
          sync={sampleSync[scenario.sync]}
          currentPage={place === null ? scenario.menuPage : place === "booking" ? "parcels" : place}
          initialDialog={place === null ? scenario.dialog : null}
          onOpenRefused={() => go({ place: "booking" })}
          switchOrganisation={(organisation) =>
            go({ organisation, scenario: "ready", place: null })
          }
          signOut={() => go({ place: "signedOut" })}
        >
          <DemoPage selection={selection} />
        </AppShell>
      </HrefProvider>
    </ClockProvider>
  );
}
