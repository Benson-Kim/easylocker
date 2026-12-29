import type { Role, StaffRequestStatus } from "@easylocker/contracts";

export type { Role };

export interface HeldRole {
  /** The record of this one role. It is what changes or ends. */
  id: string;
  version: number;
  role: Role;
  /** False while the person has not accepted. */
  isActive: boolean;
  since: number;
  /** Until when an invitation can be accepted. Null for a role in force. */
  endsAt: number | null;
}

export interface Person {
  id: string;
  name: string;
  phone: string | null;
  /** What they have now or are invited to, the strongest first. Empty for somebody who left. */
  roles: readonly HeldRole[];
  lastSignInAt: number | null;
}

export const PEOPLE_VIEWS = ["here", "invited", "left"] as const;
export type PeopleView = (typeof PEOPLE_VIEWS)[number];

export interface PeopleFilter {
  view: PeopleView;
  role: Role | null;
  /** At least two letters, or four digits of a phone number. Empty for everyone. */
  search: string;
}

export interface PeoplePage {
  asOf: number;
  people: readonly Person[];
  nextCursor: string | null;
}

export interface Business {
  id: string;
  name: string;
  roles: readonly Role[];
  /** When not, our own staff take people out of it. */
  hasAdministrator: boolean;
  /** This person is. Somebody else has to be one before they can leave. */
  isOnlyAdministrator: boolean;
}

/** A role that nobody else agreed to. */
export interface Unagreed {
  requestId: string;
  roleId: string;
  how: "alone" | "emergency";
}

/** What the list has to say about somebody besides their roles. Null for what could not be read. */
export interface Around {
  asOf: number;
  /** Who can agree to what a colleague asks for: administrators and operations. */
  approvers: readonly { id: string; name: string; isAdministrator: boolean }[] | null;
  /** Nobody else can agree yet, and nobody was invited who could. */
  isFirst: boolean;
  /** By the id of the person. Empty for whoever may not ask. */
  businesses: Readonly<Record<string, readonly Business[]>> | null;
  unagreed: readonly Unagreed[] | null;
}

export interface Step {
  id: string;
  at: number;
  action: string;
  role: string;
  reason: string | null;
  byId: string | null;
  byName: string | null;
}

/** A role that somebody asked for and nobody has answered. */
export interface WaitingRole {
  id: string;
  role: Role;
  byName: string | null;
}

export interface PersonDetails {
  asOf: number;
  /** Moves when a role was given, changed or taken away, or asked for. */
  version: number;
  person: Person;
  around: Around;
  /** Newest first. Null when it could not be read. */
  history: { steps: readonly Step[]; hasMore: boolean } | null;
  waiting: WaitingRole | "unread" | null;
}

export type Candidate =
  | { kind: "new"; name: string; phone: string }
  /** The role that the new one takes the place of. */
  | { kind: "instead"; roleId: string; version: number };

export interface Asked {
  who: Candidate;
  role: Role;
  reason: string;
  /** Nobody can agree yet, so this one is given without a second person. */
  isAlone: boolean;
}

export interface Removal {
  roleId: string;
  version: number;
  reason: string;
}

export type RoleRequestStatus = StaffRequestStatus;

/** Every call rejects with ApiFailure. */
export interface PeoplePort {
  list: (filter: PeopleFilter, cursor: string | null, signal: AbortSignal) => Promise<PeoplePage>;
  around: (signal: AbortSignal) => Promise<Around>;
  person: (id: string, signal: AbortSignal) => Promise<PersonDetails>;
  /** The request that waits now, or null when it was given at once. */
  ask: (asked: Asked, key: string) => Promise<{ requestId: string | null }>;
  endRole: (removal: Removal, key: string) => Promise<unknown>;
}
