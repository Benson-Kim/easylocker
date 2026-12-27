import type { MessageKey } from "../../lib/i18n/translate";
import { hasMessage } from "../../lib/i18n/translate";
import type { HeldRole, People, Person } from "./port";

const ADMINISTRATOR = "system_admin";

export const isAdministrator = ({ role, isActive }: HeldRole): boolean =>
  role === ADMINISTRATOR && isActive;

export const administratorsIn = ({ people }: People): readonly Person[] =>
  people.filter(({ roles }) => roles.some(isAdministrator));

/** What a role may do, in the order of the texts. Empty for one this page has never heard of. */
export function mayDo(role: string): readonly MessageKey[] {
  const lines: MessageKey[] = [];
  for (let line = 1; ; line += 1) {
    const key = `person.may.${role}.${line}`;
    if (!hasMessage(key)) return lines;
    lines.push(key);
  }
}

export const isInvited = ({ roles }: Person): boolean => roles.every(({ isActive }) => !isActive);

/** Those who need something first, then by name. */
export function inOrder(people: readonly Person[]): readonly Person[] {
  const rank = (one: Person) => (one.businesses.length > 0 ? 0 : isInvited(one) ? 1 : 2);
  return [...people].sort((a, b) => rank(a) - rank(b) || a.name.localeCompare(b.name));
}

export function named(people: readonly Person[], text: string): readonly Person[] {
  const parts = text.toLowerCase().split(/\s+/).filter(Boolean);
  return people.filter(({ name }) => parts.every((part) => name.toLowerCase().includes(part)));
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
  people: People,
  role: HeldRole,
  viewer: { isMe: boolean; mayManage: boolean },
): CannotEnd | null {
  if (!viewer.mayManage) return "readOnly";
  const isLast = isAdministrator(role) && people.isWhole && administratorsIn(people).length === 1;
  if (viewer.isMe) return isLast ? "ownAlone" : "own";
  return isLast ? "lastAdmin" : null;
}

/** Names that more than one person has, so that a list has to say more about them. */
export function sharedIn(people: readonly Person[]): ReadonlySet<string> {
  const names = people.map(({ name }) => name);
  return new Set(names.filter((name, index) => names.indexOf(name) !== index));
}
