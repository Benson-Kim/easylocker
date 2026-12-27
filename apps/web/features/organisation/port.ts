import type { Problem } from "../../lib/api/problem";
import type { DocumentKind, RegistrationPort, Review } from "../registration/port";

export interface OrganisationDocument {
  kind: DocumentKind;
  review: Review;
  /** Null when it has no end date. */
  endsAt: number | null;
  hasEnded: boolean;
}

export interface OrganisationDetails {
  asOf: number;
  version: number;
  name: string;
  /** Such as `pending`, `active` or `suspended`. */
  status: string;
  /** Why it was suspended, in words for the seller. Null while the server does not say. */
  stoppedBecause: string | null;
  legalType: "individual" | "business";
  /** The last characters only, as the server sends it. */
  taxNumber: string | null;
  phone: string;
  email: string | null;
  address: string | null;
  /** Null while the server tells a seller nothing about documents. */
  documents: readonly OrganisationDocument[] | null;
}

/** Only what changes. The other fields keep their values. */
export interface ContactChange {
  organisationId: string;
  version: number;
  phone?: string;
  email?: string | null;
  address?: string | null;
}

/** Every call rejects with ApiFailure. */
export interface OrganisationPort {
  read: (organisationId: string, signal: AbortSignal) => Promise<OrganisationDetails>;
  change: (change: ContactChange, key: string) => Promise<OrganisationDetails>;
  /** The details as they are now, from the refusal of a change to an older copy of them. */
  inClash: (problem: Problem) => OrganisationDetails | null;
  /** Left out while the server takes no documents. Nobody is asked for any then. */
  sendDocument?: NonNullable<RegistrationPort["sendDocument"]>;
}
