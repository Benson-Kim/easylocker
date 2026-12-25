"use client";

import { useRouter } from "next/navigation";
import { useMemo } from "react";

import { pages } from "../../lib/navigation/entries";
import { canOpen } from "../../lib/navigation/menu";
import type { ParcelView } from "../../lib/navigation/parcelViews";
import { switches } from "../../lib/switches";
import { filtersFor } from "../parcels/model";
import { ParcelList } from "../parcels/ParcelList";
import type { ParcelFilters } from "../parcels/port";
import { unsentBookings } from "./model";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

/** `view` is a group another page linked to. It lasts until the person filters for themselves. */
export function ParcelsPage({ view = null }: { view?: ParcelView | null }) {
  const router = useRouter();
  const workspace = useWorkspace();
  const { organisation, outbox, online, filters, setFilters, parcelList, onSynced } = workspace;
  const { drafts, sending } = outbox;
  const unsent = useMemo(
    () => unsentBookings(drafts, sending, switches.payOnDelivery),
    [drafts, sending],
  );
  const shown = useMemo(() => (view ? filtersFor(view) : filters), [view, filters]);
  const onFilter = (next: ParcelFilters) => {
    setFilters(next);
    if (view) router.replace(pages.parcels.path);
  };
  return (
    <Permitted page="parcels">
      <ParcelList
        port={parcelList}
        unsent={unsent}
        online={online}
        filters={shown}
        onFilter={onFilter}
        canBook={canOpen("book", organisation.permissions)}
        onLoaded={onSynced}
      />
    </Permitted>
  );
}
