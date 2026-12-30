import type { Role } from "@easylocker/contracts";

import { hasMessage, type MessageKey, type Translator } from "../../lib/i18n/translate";
import { STAFF_ROLES } from "../../lib/navigation/roles";
import { type Around, type HeldRole, PEOPLE_VIEWS, type PeopleFilter, type Person } from "./port";

const ADMINISTRATOR = "system_admin";
/** Whoever hands out roles does not also approve sellers, places and devices. */
const KEPT_APART: readonly Role[] = ["system_admin", "operations"];
/** The first colleague has to be able to agree to the next ones. */
const CAN_AGREE: readonly string[] = ["system_admin", "operations"];
/** Whether this role lets somebody agree to what others ask for. */
export const canAgree = (role: string | null) => role !== null && CAN_AGREE.includes(role);

export const isAdministrator = ({ role, isActive }: HeldRole): boolean =>
  role === ADMINISTRATOR && isActive;

/** Null when nobody could say. */
export function administratorsIn({ approvers }: Around): number | null {
  return approvers && approvers.filter((one) => one.isAdministrator).length;
}

/** What a role may do, in the order of the texts. Empty for one this page has never heard of. */
export function mayDo(role: string): readonly MessageKey[] {
  const lines: MessageKey[] = [];
  for (let line = 1; ; line += 1) {
    const key = `person.may.${role}.${line}`;
    if (!hasMessage(key)) return lines;
    lines.push(key);
  }
}

/** What people expect of a role and it does not allow. Null when there is nothing to say. */
export function mayNot(role: string): MessageKey | null {
  const key = `person.mayNot.${role}`;
  return hasMessage(key) ? key : null;
}

/** What somebody can do more and less once their roles change, in words that both share. */
export function difference(
  before: readonly string[],
  after: readonly string[],
  { t }: Pick<Translator, "t">,
): { gained: readonly string[]; lost: readonly string[] } {
  const linesOf = (roles: readonly string[]) => [
    ...new Set(roles.flatMap((role) => mayDo(role).map((key) => t(key)))),
  ];
  const [old, next] = [linesOf(before), linesOf(after)];
  return {
    gained: next.filter((line) => !old.includes(line)),
    lost: old.filter((line) => !next.includes(line)),
  };
}

export const activeRoles = ({ roles }: Person): readonly Role[] =>
  roles.filter(({ isActive }) => isActive).map(({ role }) => role);

export type PersonMark =
  "emergency" | "bothRoles" | "business" | "left" | "ended" | "invited" | "active";

/** An invitation that nobody can accept any more. */
export const hasEnded = ({ endsAt }: HeldRole, now: number) => endsAt !== null && endsAt <= now;

/** What stands out about somebody, the most pressing first. Never empty. */
export function marksOf(person: Person, around: Around | null, now: number): readonly PersonMark[] {
  const held = activeRoles(person);
  const isEmergency = around?.unagreed?.some(
    ({ how, roleId }) => how === "emergency" && person.roles.some(({ id }) => id === roleId),
  );
  const marks: PersonMark[] = [
    ...(isEmergency ? ["emergency" as const] : []),
    ...(KEPT_APART.every((role) => held.includes(role)) ? ["bothRoles" as const] : []),
    ...((around?.businesses?.[person.id]?.length ?? 0) > 0 ? ["business" as const] : []),
  ];
  if (marks.length > 0) return marks;
  if (held.length > 0) return ["active"];
  if (person.roles.length === 0) return ["left"];
  return [person.roles.every((role) => hasEnded(role, now)) ? "ended" : "invited"];
}

/** As much of the end of a phone number as it takes to tell this one from the others. */
export function phoneEnd(phone: string, others: readonly string[]): string {
  for (let digits = 3; digits < phone.length; digits += 1) {
    const end = phone.slice(-digits);
    if (!others.some((other) => other.endsWith(end))) return end;
  }
  return phone;
}

/** What to add to a name that somebody else on the same page has too. Null when it is the only one. */
export function toldApartBy(person: Person, people: readonly Person[]): string | null {
  const others = people.filter(({ id, name }) => id !== person.id && name === person.name);
  if (others.length === 0 || person.phone === null) return null;
  return phoneEnd(
    person.phone,
    others.flatMap(({ phone }) => phone ?? []),
  );
}

export type EndingKind = "remove" | "withdraw" | "takeRole";

/** What ending this role means to the person. */
export function endingOf({ roles }: Person, { isActive, id }: HeldRole): EndingKind {
  if (!isActive) return "withdraw";
  return roles.some((other) => other.isActive && other.id !== id) ? "takeRole" : "remove";
}

export type CannotEnd = "own" | "ownAlone" | "lastAdmin" | "readOnly";

/** Why this person cannot end this role. The server decides again. */
export function whyNotEnd(
  around: Around,
  role: HeldRole,
  viewer: { isMe: boolean; mayManage: boolean },
): CannotEnd | null {
  if (!viewer.mayManage) return "readOnly";
  const isLast = isAdministrator(role) && administratorsIn(around) === 1;
  if (viewer.isMe) return isLast ? "ownAlone" : "own";
  return isLast ? "lastAdmin" : null;
}

export type CannotGive = "has" | "apart" | "cannotAgree";

/** Why this role cannot be asked for. The server decides again. */
export function whyNotGive(
  role: Role,
  { kept, isAlone }: { kept: readonly Role[]; isAlone: boolean },
): CannotGive | null {
  if (kept.includes(role)) return "has";
  if (KEPT_APART.includes(role) && kept.some((one) => KEPT_APART.includes(one))) return "apart";
  return isAlone && !CAN_AGREE.includes(role) ? "cannotAgree" : null;
}

const SHORTEST_NAME = 2;
const FEWEST_DIGITS = 4;

/** Whether the server can look for this. A number has to be long enough not to match everyone. */
export function canBeLookedFor(text: string): boolean {
  const typed = text.trim();
  if (!/^[\d\s+()-]+$/.test(typed)) return typed.length >= SHORTEST_NAME;
  return typed.replace(/\D/g, "").length >= FEWEST_DIGITS;
}

/** The values come from the address bar. What was searched is never there, because it is a name. */
export function peopleFilterFrom(query: {
  show?: unknown;
  role?: unknown;
}): Omit<PeopleFilter, "search"> {
  return {
    view: PEOPLE_VIEWS.find((one) => one === query.show) ?? "here",
    role: STAFF_ROLES.find((one) => one === query.role) ?? null,
  };
}

export function peopleHref({ view, role }: Omit<PeopleFilter, "search">): string {
  const query = new URLSearchParams();
  if (view !== "here") query.set("show", view);
  if (role) query.set("role", role);
  const text = query.toString();
  return text ? `/users?${text}` : "/users";
}
