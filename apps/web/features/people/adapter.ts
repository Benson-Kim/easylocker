import type { StaffPersonItem } from "@easylocker/contracts";

import type { ApiClient } from "../../lib/api/client";
import { type StaffApi, staffApi } from "../../lib/api/staffApi";
import { ROLE_KEYS } from "../../lib/navigation/roles";
import type { Around, Business, HeldRole, PeoplePort, Person, Unagreed, WaitingRole } from "./port";

const PAGE_SIZE = 50;
const MOST = 100;
const STEPS_SHOWN = 20;
const APPROVING = ["system_admin", "operations"] as const;

const instant = (value: string | null) => (value === null ? null : Date.parse(value));
const strength = ({ role }: HeldRole) => ROLE_KEYS.findIndex((one) => one === role);

export function personOf(item: StaffPersonItem): Person {
  const roles = item.roles
    .filter(({ status }) => status !== "removed")
    .map(({ member_id, version, role, status, since, invitation_ends_at: ends }) => ({
      ...{ id: member_id, version, role, isActive: status === "active" },
      since: Date.parse(since),
      endsAt: instant(ends),
    }))
    .sort((a, b) => strength(a) - strength(b));
  return {
    id: item.id,
    name: item.full_name,
    phone: item.phone,
    roles,
    lastSignInAt: instant(item.last_sign_in_at),
  };
}

/** The version of every role together, so that any change of one shows. */
const markOf = ({ roles }: StaffPersonItem) =>
  roles.reduce((sum, { version }) => sum + version, roles.length);

export interface PeopleReader {
  organisationId: string;
  personId: string;
  /** Only those who manage staff are told who else belongs to a business. */
  managesStaff: boolean;
}

export function peopleAdapter(api: ApiClient, reader: PeopleReader): PeoplePort {
  const staff = staffApi(api);
  const orNull = <Value>(asked: Promise<Value>, signal: AbortSignal) =>
    asked.catch(() => {
      signal.throwIfAborted();
      return null;
    });

  async function businessesOf(signal: AbortSignal): Promise<Around["businesses"]> {
    if (!reader.managesStaff) return {};
    const page = await orNull(staff.staffConflicts({ limit: MOST }, signal), signal);
    if (!page || page.next_cursor !== null) return null;
    return Object.fromEntries(
      page.items.map(({ id, organisations }) => [
        id,
        organisations.map((one): Business => ({
          id: one.id,
          name: one.name,
          roles: one.roles,
          hasAdministrator: one.has_administrator,
          isOnlyAdministrator: one.only_administrator,
        })),
      ]),
    );
  }

  async function unagreedOf(signal: AbortSignal): Promise<Around["unagreed"]> {
    const pages = await orNull(
      Promise.all(
        (["alone", "emergency"] as const).map((status) =>
          staff.staffRequests({ status, limit: MOST }, signal),
        ),
      ),
      signal,
    );
    return (
      pages &&
      pages.flatMap(({ items }) =>
        items.flatMap(({ id, member_id, status }): Unagreed[] =>
          member_id === null
            ? []
            : [
                {
                  requestId: id,
                  roleId: member_id,
                  how: status === "emergency" ? "emergency" : "alone",
                },
              ],
        ),
      )
    );
  }

  async function around(signal: AbortSignal): Promise<Around> {
    const [holders, businesses, unagreed] = await Promise.all([
      orNull(
        Promise.all(APPROVING.map((role) => staff.staff({ role, limit: MOST }, signal))),
        signal,
      ),
      businessesOf(signal),
      unagreedOf(signal),
    ]);
    const people = new Map(
      (holders ?? []).flatMap(({ items }) => items.map((one) => [one.id, personOf(one)] as const)),
    );
    const approvers = [...people.values()].flatMap(({ id, name, roles }) => {
      const held = roles.filter(
        ({ role, isActive }) => isActive && APPROVING.some((one) => one === role),
      );
      return held.length === 0
        ? []
        : [{ id, name, isAdministrator: held.some(({ role }) => role === "system_admin") }];
    });
    return {
      asOf: Math.min(...(holders ?? []).map(({ as_of }) => Date.parse(as_of))),
      approvers: holders && approvers,
      isFirst: holders !== null && [...people.keys()].every((id) => id === reader.personId),
      businesses,
      unagreed,
    };
  }

  async function waitingFor(
    { roles, phone }: Person,
    signal: AbortSignal,
  ): Promise<WaitingRole | "unread" | null> {
    const page = await orNull(staff.staffRequests({ status: "open", limit: MOST }, signal), signal);
    if (!page) return "unread";
    const found = page.items.find(
      (one) =>
        one.status === "open" &&
        (one.member_id === null
          ? one.phone !== null && one.phone === phone
          : roles.some(({ id }) => id === one.member_id)),
    );
    if (!found) return page.next_cursor === null ? null : "unread";
    return { id: found.id, role: found.role, byName: found.requested_by_name };
  }

  return {
    around,
    list: async ({ view, role, search }, cursor, signal) => {
      const page = await staff.staff(
        {
          ...{ limit: PAGE_SIZE, cursor },
          ...(view === "here" ? {} : { state: view }),
          ...(role ? { role } : {}),
          ...(search ? { search } : {}),
        },
        signal,
      );
      return {
        asOf: Date.parse(page.as_of),
        people: page.items.map(personOf),
        nextCursor: page.next_cursor,
      };
    },
    person: async (id, signal) => {
      const found = await staff.staffPerson(id, signal);
      const person = personOf(found);
      const [beside, history, waiting] = await Promise.all([
        around(signal),
        orNull(staff.staffHistory(id, { limit: STEPS_SHOWN }, signal), signal),
        waitingFor(person, signal),
      ]);
      return {
        asOf: Date.parse(found.as_of),
        version: markOf(found) * 2 + (waiting ? 1 : 0),
        person,
        around: beside,
        history: history && {
          steps: history.items.map((one) => ({
            id: one.id,
            at: Date.parse(one.happened_at),
            action: one.action,
            role: one.role,
            reason: one.reason,
            byId: one.by_id,
            byName: one.by_name,
          })),
          hasMore: history.next_cursor !== null,
        },
        waiting,
      };
    },
    ask: async ({ who, role, reason, isAlone }, key) => {
      const organisationId = reader.organisationId;
      if (who.kind === "instead") {
        const member = { id: who.roleId, version: who.version };
        const body = { organisation_id: organisationId, member, role, reason };
        return { requestId: (await staff.askStaff(body, key)).id };
      }
      const person = { full_name: who.name, phone: who.phone, role, reason };
      if (isAlone) {
        await staff.addMember(organisationId, person, key);
        return { requestId: null };
      }
      const asked = await staff.askStaff({ organisation_id: organisationId, ...person }, key);
      return { requestId: asked.id };
    },
    endRole: ({ roleId, version, reason }, key) =>
      staff.removeMember(reader.organisationId, roleId, { version, reason }, key),
  };
}

export type StaffRequestDto = Awaited<ReturnType<StaffApi["staffRequests"]>>["items"][number];
