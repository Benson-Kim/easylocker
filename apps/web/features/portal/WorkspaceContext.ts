"use client";

import { createContext, type RefObject, useContext } from "react";

import type { Draft } from "../booking/drafts";
import type { BookingPort } from "../booking/port";
import type { CollectionArea } from "../booking/useBooking";
import type { Outbox } from "../booking/useOutbox";
import type { ParcelDetailPort } from "../parcel-detail/port";
import type { ParcelFilters, ParcelListPort } from "../parcels/port";
import type { RecipientsPort } from "../recipients/port";
import type { LabelPort } from "../label/port";
import type { RegistrationPort } from "../registration/port";
import type { ReturnsPort } from "../returns/port";
import type { SellerHomePort } from "../seller-home/port";
import type { HeldOrganisation } from "../session/port";

/** What the pages of one organisation share. It is thrown away when the organisation changes. */
export interface Workspace {
  organisation: HeldOrganisation;
  parcelList: ParcelListPort;
  parcelDetail: ParcelDetailPort;
  booking: BookingPort;
  recipients: RecipientsPort;
  sellerHome: SellerHomePort;
  returns: ReturnsPort;
  label: LabelPort;
  registration: RegistrationPort;
  outbox: Outbox;
  online: boolean;
  filters: ParcelFilters;
  setFilters: (filters: ParcelFilters) => void;
  onSynced: (asOf: number) => void;
  /** The booking being typed, so that a look at another page does not lose it. */
  work: RefObject<Draft | null>;
  collectionArea: CollectionArea;
  reloadSession: () => void;
}

export const WorkspaceContext = createContext<Workspace | null>(null);

export function useWorkspace(): Workspace {
  const workspace = useContext(WorkspaceContext);
  if (!workspace) throw new Error("useWorkspace needs a WorkspaceContext");
  return workspace;
}
