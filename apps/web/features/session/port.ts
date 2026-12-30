import type { SessionOrganisation } from "../shell/model";

export interface HeldOrganisation extends SessionOrganisation {
  /** Such as `pending`, `active` or `suspended`. Only an active seller can book. */
  status: string;
}

export interface SignedInSession {
  personId: string;
  personName: string;
  organisations: readonly HeldOrganisation[];
  /** Null when the person belongs to none, or has not chosen. */
  currentOrganisationId: string | null;
  hasInvitations: boolean;
  asOf: number;
}

/** Every call rejects with ApiFailure. */
export interface SessionPort {
  load: (signal: AbortSignal) => Promise<SignedInSession>;
  switchOrganisation: (organisationId: string, key: string) => Promise<SignedInSession>;
  signOut: (key: string) => Promise<unknown>;
}
