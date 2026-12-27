import type { Problem } from "../../lib/api/problem";
import type { PageOf } from "../../lib/usePaged";

export const SELLER_ROLES = ["seller_admin", "seller_staff"] as const;
export type SellerRole = (typeof SELLER_ROLES)[number];

/** One role one person holds. The server keeps a record, and a version, for each. */
export interface HeldRole {
  memberId: string;
  version: number;
  role: string;
  /** Such as `invited` or `active`. */
  status: string;
  since: number;
}

export interface TeamMember {
  personId: string;
  /** For somebody invited, what the inviter typed. Their own name comes once they accept. */
  name: string;
  phone: string | null;
  roles: readonly HeldRole[];
}

export interface TeamPage extends PageOf {
  members: readonly TeamMember[];
}

export interface Invitation {
  name: string;
  phone: string;
  role: SellerRole;
}

/** What one change of role comes down to for the server. */
export type RoleStep =
  | { kind: "change"; memberId: string; version: number; role: SellerRole }
  | { kind: "drop"; memberId: string; version: number };

/** Every call rejects with ApiFailure. */
export interface TeamPort {
  list: (cursor: string | null, signal: AbortSignal) => Promise<TeamPage>;
  /** Answers `active` for somebody who already works here, and `invited` for anyone else. */
  invite: (invitation: Invitation, key: string) => Promise<HeldRole>;
  setRole: (step: RoleStep, key: string) => Promise<HeldRole>;
  /** Ends every role given, in that order, and stops at the first the server refuses. */
  remove: (roles: readonly HeldRole[], key: string) => Promise<unknown>;
  /** The role as it is now, from the refusal of a change to an older copy of it. */
  inClash: (problem: Problem) => HeldRole | null;
}
