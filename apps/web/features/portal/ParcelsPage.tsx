"use client";

import { useMemo } from "react";

import { canOpen } from "../../lib/navigation/menu";
import { ParcelList } from "../parcels/ParcelList";
import { unsentBookings } from "./model";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function ParcelsPage() {
  const workspace = useWorkspace();
  const { organisation, outbox, online, filters, setFilters, parcelList, onSynced } = workspace;
  const { drafts, sending } = outbox;
  const unsent = useMemo(() => unsentBookings(drafts, sending), [drafts, sending]);
  return (
    <Permitted page="parcels">
      <ParcelList
        port={parcelList}
        unsent={unsent}
        online={online}
        filters={filters}
        onFilter={setFilters}
        canBook={canOpen("book", organisation.permissions)}
        onLoaded={onSynced}
      />
    </Permitted>
  );
}
