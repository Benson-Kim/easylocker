import type { SessionOrganisation } from "../shell/model";

export interface HeldOrganisation extends SessionOrganisation {
  /** Such as `pending`, `active` or `suspended`. Only an active seller can book. */
  status: string;
}

/** Somebody asked this person to work with them. It counts for nothing until the person agrees. */
export interface OpenInvitation {
  id: string;
  organisationId: string;
  organisationName: string;
  role: string;
}

export interface SignedInSession {
  personId: string;
  personName: string;
  organisations: readonly HeldOrganisation[];
  /** Null when the person belongs to none, or has not chosen. */
  currentOrganisationId: string | null;
  invitations: readonly OpenInvitation[];
  asOf: number;
}

export interface InvitationAnswer {
  invitation: OpenInvitation;
  accepts: boolean;
}

/** Every call rejects with ApiFailure. */
export interface SessionPort {
  load: (signal: AbortSignal) => Promise<SignedInSession>;
  switchOrganisation: (organisationId: string, key: string) => Promise<SignedInSession>;
  signOut: (key: string) => Promise<unknown>;
  answerInvitation: (answer: InvitationAnswer, key: string) => Promise<unknown>;
}
