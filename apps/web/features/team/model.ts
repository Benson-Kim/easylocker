import type { ProblemCode } from "../../lib/api/problem";
import { normalisePhone } from "@easylocker/rules";

import type { WriteTrouble } from "../../components/WriteProblem";
import type { MutationState } from "../../lib/api/useMutation";
import { DEFAULT_COUNTRY } from "../../lib/format/defaults";
import { formatPhone } from "../../lib/format/phone";
import type { TimeFormat } from "../../lib/format/values";
import type { MessageKey, Translator } from "../../lib/i18n/translate";
import { roleLabel } from "../../lib/navigation/roles";
import {
  type HeldRole,
  type RoleStep,
  SELLER_ROLES,
  type SellerRole,
  type TeamMember,
} from "./port";

type Words = Pick<Translator, "t">;

const isSellerRole = (role: string): role is SellerRole => SELLER_ROLES.some((one) => one === role);

/** An administrator can do everything staff can, so the higher of two roles says it all. */
export function sellerRoleOf({ roles }: TeamMember): SellerRole | null {
  return SELLER_ROLES.find((role) => roles.some((held) => held.role === role)) ?? null;
}

/**
 * The one write that leads to the wanted role. Null when the person has it already. Nobody ever
 * needs two writes, so no change of role can stop half way.
 */
export function roleStep({ roles }: TeamMember, wanted: SellerRole): RoleStep | null {
  const own = roles.filter(({ role }) => isSellerRole(role));
  const other = own.find(({ role }) => role !== wanted);
  if (!other) return null;
  const { memberId, version } = other;
  if (!own.some(({ role }) => role === wanted)) {
    return { kind: "change", memberId, version, role: wanted };
  }
  return wanted === "seller_admin" ? null : { kind: "drop", memberId, version };
}

/** The administrator's role first: when that one cannot go, nothing else has gone yet. */
export function removalOrder(roles: readonly HeldRole[]): HeldRole[] {
  const isAdministrator = ({ role }: HeldRole) => role === "seller_admin";
  return [...roles.filter(isAdministrator), ...roles.filter((held) => !isAdministrator(held))];
}

export function rolesInWords(roles: readonly string[], { t }: Words): string {
  const holds = (role: SellerRole) => roles.includes(role);
  if (holds("seller_admin") && holds("seller_staff")) return t("team.role.both");
  return roles
    .map((role) => t(isSellerRole(role) ? `team.role.${role}` : roleLabel(role)))
    .join(", ");
}

export interface TeamRow {
  key: string;
  name: string;
  phone: string;
  role: string;
  status: "active" | "invited";
  /** Said under an invitation. Empty for anyone else. */
  invited: string;
  isYou: boolean;
  /** Nobody can take this person's role away until somebody else has it too. */
  isOnlyAdministrator: boolean;
  canChangeRole: boolean;
  canRemove: boolean;
  member: TeamMember;
}

export interface TeamReader {
  personId: string;
  canManage: boolean;
  /** True when the whole team is on this page. Only then can anyone count the administrators. */
  isWhole: boolean;
  format: Pick<TimeFormat, "date">;
}

const isActive = ({ roles }: TeamMember) => roles.some(({ status }) => status === "active");
const isAdministrator = (member: TeamMember) =>
  isActive(member) && sellerRoleOf(member) === "seller_admin";

export function teamRows(
  members: readonly TeamMember[],
  reader: TeamReader,
  words: Words,
): TeamRow[] {
  const { personId, canManage, isWhole, format } = reader;
  const administrators = members.filter(isAdministrator).length;
  const rows = members.map((member): TeamRow => {
    const isYou = member.personId === personId;
    const active = isActive(member);
    const isOnly = isWhole && administrators === 1 && isAdministrator(member);
    const role = sellerRoleOf(member);
    const since = Math.min(...member.roles.map((held) => held.since));
    return {
      key: member.personId,
      name: member.name,
      phone: member.phone ? formatPhone(member.phone) : "",
      role: rolesInWords(
        member.roles.map((held) => held.role),
        words,
      ),
      status: active ? "active" : "invited",
      invited: active ? "" : words.t("team.invitedOn", { date: format.date(since) }),
      isYou,
      isOnlyAdministrator: canManage && isOnly,
      // Nobody raises their own role. An administrator can only step down.
      canChangeRole:
        canManage && active && !isOnly && role !== null && !(isYou && role === "seller_staff"),
      canRemove: canManage && !isYou && !isOnly,
      member,
    };
  });
  const order = ({ isYou, status }: TeamRow) => (isYou ? 0 : status === "active" ? 1 : 2);
  return rows.sort((a, b) => order(a) - order(b));
}

export type InviteField = "name" | "phone";
export type InviteProblems = Partial<Record<InviteField, MessageKey>>;

export function inviteProblems({ name, phone }: Record<InviteField, string>): InviteProblems {
  return {
    ...(name.trim() === "" ? { name: "team.problem.name" as const } : {}),
    ...(normalisePhone(phone, DEFAULT_COUNTRY) === null
      ? { phone: "admin.problem.phone" as const }
      : {}),
  };
}

export type TeamTrouble =
  | WriteTrouble
  | { kind: "badPhone" }
  | { kind: "alreadyHere" }
  | { kind: "lastAdministrator" }
  | { kind: "signInAgain" };

const known: Readonly<Partial<Record<ProblemCode, TeamTrouble>>> = {
  stale_version: { kind: "changed" },
  member_removed: { kind: "changed" },
  already_a_member: { kind: "alreadyHere" },
  last_administrator: { kind: "lastAdministrator" },
  proof_needed: { kind: "signInAgain" },
  invalid_phone: { kind: "badPhone" },
};

export function teamTrouble(state: MutationState): TeamTrouble | null {
  if (state.kind !== "failed") return null;
  const { problem, isRefusal } = state.failure;
  if (!isRefusal) return { kind: "unknown" };
  const found = Object.hasOwn(known, problem.code) ? known[problem.code] : undefined;
  if (found) return found;
  if (problem.status === 403) return { kind: "noPermission" };
  if (problem.status === 404) return { kind: "changed" };
  if (problem.status === 429) return { kind: "tooMany", until: problem.retryAt };
  return { kind: "broken", reference: problem.reference };
}
