import type { ApiClient } from "../../lib/api/client";
import { type PageQuery, staffApi } from "../../lib/api/staffApi";
import { ROLE_KEYS } from "../../lib/navigation/roles";
import type { HeldRole, PeoplePort, Person } from "./port";

const PAGE_SIZE = 100;
const MOST_PAGES = 5;

interface Page<Item> {
  as_of: string;
  items: Item[];
  next_cursor: string | null;
}

/** Follows the pages, because the roles of one person can be on different ones. */
async function readAll<Item>(ask: (query: PageQuery) => Promise<Page<Item>>) {
  const items: Item[] = [];
  let cursor: string | null = null;
  let asOf = Infinity;
  for (let page = 0; page < MOST_PAGES; page += 1) {
    const found: Page<Item> = await ask({ limit: PAGE_SIZE, cursor });
    items.push(...found.items);
    asOf = Math.min(asOf, Date.parse(found.as_of));
    cursor = found.next_cursor;
    if (cursor === null) break;
  }
  return { items, asOf, isWhole: cursor === null };
}

const strength = ({ role }: HeldRole) => {
  const at = ROLE_KEYS.findIndex((one) => one === role);
  return at < 0 ? ROLE_KEYS.length : at;
};

export function peopleAdapter(
  api: ApiClient,
  { organisationId, managesStaff }: { organisationId: string; managesStaff: boolean },
): PeoplePort {
  const staff = staffApi(api);
  return {
    load: async (signal) => {
      const [members, both] = await Promise.all([
        readAll((query) => staff.members(organisationId, query, signal)),
        managesStaff
          ? readAll((query) => staff.staffConflicts(query, signal)).catch(() => {
              signal.throwIfAborted();
              return null;
            })
          : { items: [], isWhole: true },
      ]);
      const people = new Map<string, Person & { roles: HeldRole[] }>();
      for (const item of members.items) {
        const person = people.get(item.user_id) ?? {
          id: item.user_id,
          name: item.full_name,
          phone: item.phone,
          roles: [],
          businesses: (both?.items.find(({ id }) => id === item.user_id)?.organisations ?? []).map(
            ({ id, name, roles }) => ({ id, name, roles }),
          ),
        };
        person.roles.push({
          id: item.id,
          version: item.version,
          role: item.role,
          isActive: item.status === "active",
          addedAt: Date.parse(item.created_at),
        });
        people.set(item.user_id, person);
      }
      for (const { roles } of people.values()) roles.sort((a, b) => strength(a) - strength(b));
      return {
        asOf: members.asOf,
        version: members.items.reduce((sum, item) => sum + item.version, 0),
        people: [...people.values()],
        isWhole: members.isWhole,
        areBusinessesRead: both?.isWhole ?? false,
      };
    },
    endRole: ({ roleId, version, reason }, key) =>
      staff.removeMember(organisationId, roleId, { version, reason }, key),
  };
}
