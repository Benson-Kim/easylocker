import type { ApiClient } from "../../lib/api/client";
import type { HeldRole, TeamMember, TeamPort } from "./port";

/** The most the server gives at once, so that a person with two roles is rarely split in two. */
const PAGE_SIZE = 100;

type MemberDto = Awaited<ReturnType<ApiClient["members"]>>["items"][number];

const heldRole = ({ id, version, role, status, created_at }: MemberDto): HeldRole => ({
  memberId: id,
  version,
  role,
  status,
  since: Date.parse(created_at),
});

/** The server lists roles. People read a list of people. */
export function peopleIn(items: readonly MemberDto[]): TeamMember[] {
  const people = new Map<string, TeamMember>();
  for (const item of items) {
    const { user_id: personId, full_name: name, phone } = item;
    const known = people.get(personId);
    const roles = [...(known?.roles ?? []), heldRole(item)];
    people.set(personId, { ...(known ?? { personId, name, phone }), roles });
  }
  return [...people.values()];
}

export function teamAdapter(api: ApiClient, organisationId: string): TeamPort {
  return {
    list: async (cursor, signal) => {
      const answer = await api.members(organisationId, { cursor, limit: PAGE_SIZE }, signal);
      return {
        asOf: Date.parse(answer.as_of),
        nextCursor: answer.next_cursor,
        members: peopleIn(answer.items),
      };
    },
    invite: async ({ name, phone, role }, key) =>
      heldRole(await api.inviteMember(organisationId, { full_name: name, phone, role }, key)),
    setRole: async (step, key) => {
      const { memberId, version } = step;
      return heldRole(
        step.kind === "change"
          ? await api.changeMemberRole(organisationId, memberId, { version, role: step.role }, key)
          : await api.removeMember(organisationId, memberId, { version }, key),
      );
    },
    remove: async (roles, key) => {
      for (const { memberId, version } of roles) {
        await api.removeMember(organisationId, memberId, { version }, `${key}-${memberId}`);
      }
    },
    inClash: ({ clash }) => {
      if (!clash) return null;
      const values = clash.values as Partial<MemberDto>;
      if (typeof values.id !== "string" || typeof values.role !== "string") return null;
      return heldRole({ ...(values as MemberDto), version: clash.version });
    },
  };
}
