"use client";

import { useRouter } from "next/navigation";
import { useCallback, useMemo } from "react";

import { pages } from "../../lib/navigation/entries";
import { canOpen } from "../../lib/navigation/menu";
import type { ParcelView } from "../../lib/navigation/parcelViews";
import { useLoad } from "../../lib/useLoad";
import { filtersFor } from "../parcels/model";
import { ParcelList } from "../parcels/ParcelList";
import type { ParcelFilters } from "../parcels/port";
import { unsentBookings } from "./model";
import { Permitted } from "./Permitted";
import { useWorkspace, type Workspace } from "./WorkspaceContext";

/** Asked only when a draft has an amount to collect, which may not be possible yet. */
function useTakesPayOnDelivery({ outbox, booking }: Workspace): boolean | null {
  const isAsked = outbox.drafts.some(({ form }) => form.payOnDelivery.trim() !== "");
  const load = useCallback(
    (signal: AbortSignal) => (isAsked ? booking.takesPayOnDelivery(signal) : Promise.resolve(null)),
    [isAsked, booking],
  );
  const { state } = useLoad(load);
  return state.kind === "ready" ? state.value : null;
}

/** `view` is a group another page linked to. It lasts until the person filters for themselves. */
export function ParcelsPage({ view = null }: { view?: ParcelView | null }) {
  const router = useRouter();
  const workspace = useWorkspace();
  const { organisation, outbox, online, filters, setFilters, parcelList, onSynced } = workspace;
  const { drafts, sending } = outbox;
  const takesPayment = useTakesPayOnDelivery(workspace);
  const unsent = useMemo(
    () => unsentBookings(drafts, sending, takesPayment),
    [drafts, sending, takesPayment],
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
