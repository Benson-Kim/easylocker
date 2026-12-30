"use client";

import { createContext, useContext } from "react";

import type { AccountPort } from "../account/port";
import type { BookingPort } from "../booking/port";
import type { CollectionArea } from "../booking/useBooking";
import type { Outbox } from "../booking/useOutbox";
import type { ParcelDetailPort } from "../parcel-detail/port";
import type { ParcelFilters, ParcelListPort } from "../parcels/port";
import type { RecipientsPort } from "../recipients/port";
import type { RecipientDone } from "../recipients/useRecipientList";
import type { BuyerLinkPort } from "../buyer-link/port";
import type { BuyerReportPort } from "../buyer-report/port";
import type { LabelPort } from "../label/port";
import type { RegistrationPort } from "../registration/port";
import type { OrganisationPort } from "../organisation/port";
import type { PayOnDeliveryPort } from "../pay-on-delivery/port";
import type { ReturnsPort } from "../returns/port";
import type { SellerHomePort } from "../seller-home/port";
import type { TillPort } from "../till/port";
import type { HeldOrganisation, OpenInvitation, SessionPort } from "../session/port";
import type { TeamPort } from "../team/port";

/** What the pages of one organisation share. It is thrown away when the organisation changes. */
export interface Workspace {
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
  /** The details were just saved, for their page to say once. */
  isOrganisationSaved: boolean;
  setIsOrganisationSaved: (isSaved: boolean) => void;
  personId: string;
  team: TeamPort;
  account: AccountPort;
  session: SessionPort;
  invitations: readonly OpenInvitation[];
  /** Clears this device and leaves, once the server has ended every sign-in. */
  onSignedOutEverywhere: () => void;
  /** Where this person sets the till. Null when they may not. */
  tillHref: string | null;
  label: LabelPort;
  buyerLink: BuyerLinkPort;
  buyerReport: BuyerReportPort;
  registration: RegistrationPort;
  outbox: Outbox;
  online: boolean;
  filters: ParcelFilters;
  setFilters: (filters: ParcelFilters) => void;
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
