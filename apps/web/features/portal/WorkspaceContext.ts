"use client";

import { createContext, useContext } from "react";

import type { ApiClient } from "../../lib/api/client";
import type { BookingPort } from "../booking/port";
import type { CollectionArea } from "../booking/useBooking";
import type { Outbox } from "../booking/useOutbox";
import type { ParcelDetailPort } from "../parcel-detail/port";
import type { ParcelFilters, ParcelListPort } from "../parcels/port";
import type { RecipientsPort } from "../recipients/port";
import type { RecipientDone } from "../recipients/useRecipientList";
import type { LabelPort } from "../label/port";
import type { RegistrationPort } from "../registration/port";
import type { OrganisationPort } from "../organisation/port";
import type { PayOnDeliveryPort } from "../pay-on-delivery/port";
import type { ReturnsPort } from "../returns/port";
import type { SellerHomePort } from "../seller-home/port";
import type { TillPort } from "../till/port";
import type { HeldOrganisation } from "../session/port";

/** What the pages of one organisation share. It is thrown away when the organisation changes. */
export interface Workspace {
  /** For the pages of our own staff, which make their own ports. */
  api: ApiClient;
  personId: string;
  organisation: HeldOrganisation;
  parcelList: ParcelListPort;
  parcelDetail: ParcelDetailPort;
  booking: BookingPort;
  recipients: RecipientsPort;
  sellerHome: SellerHomePort;
  returns: ReturnsPort;
  payOnDelivery: PayOnDeliveryPort;
  till: TillPort;
  organisationDetails: OrganisationPort;
  /** Where this person sets the till. Null when they may not. */
  tillHref: string | null;
  label: LabelPort;
  registration: RegistrationPort;
  outbox: Outbox;
  online: boolean;
  filters: ParcelFilters;
  setFilters: (filters: ParcelFilters) => void;
  /** What our own staff typed in the top bar. Kept here because an address is kept by browsers. */
  lookingFor: { text: string; turn: number };
  onSynced: (asOf: number) => void;
  collectionArea: CollectionArea;
  /** What was just done to a recipient, for the list to say once. */
  recipientDone: RecipientDone | null;
  setRecipientDone: (done: RecipientDone | null) => void;
  reloadSession: () => void;
}

export const WorkspaceContext = createContext<Workspace | null>(null);

export function useWorkspace(): Workspace {
  const workspace = useContext(WorkspaceContext);
  if (!workspace) throw new Error("useWorkspace needs a WorkspaceContext");
  return workspace;
}
