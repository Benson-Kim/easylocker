import type { ApiClient } from "../../lib/api/client";
import { type StaffApi, staffApi } from "../../lib/api/staffApi";
import type { Choice } from "./port";

const MOST = 100;
const MOST_PAGES = 5;
const MOST_CARRIERS = 10;
const DIGITS = 3;

type Member = Awaited<ReturnType<StaffApi["members"]>>["items"][number];

async function membersOf(staff: StaffApi, organisationId: string, signal: AbortSignal) {
  const found: Member[] = [];
  let cursor: string | null = null;
  for (let turn = 0; turn < MOST_PAGES; turn += 1) {
    const page: Awaited<ReturnType<StaffApi["members"]>> = await staff.members(
      organisationId,
      { limit: MOST, cursor },
      signal,
    );
    found.push(...page.items);
    cursor = page.next_cursor;
    if (cursor === null) break;
  }
  return found;
}

/**
 * Everybody who rides now: our own people, and those of each carrier that has a phone with us. The
 * server has no list of riders, so they are put together from the devices and the members.
 */
export async function ridersOf(
  api: ApiClient,
  ownOrganisationId: string,
  signal: AbortSignal,
): Promise<Choice[]> {
  const staff = staffApi(api);
  const phones = await staff.devices({ kind: "field_phone", limit: MOST }, signal);
  const others = phones.items.map(({ organisation_id: id }) => id);
  const working = new Set(
    phones.items.flatMap(({ user_id: id, status }) => (status === "active" && id ? [id] : [])),
  );
  const isWhole = phones.next_cursor === null;
  const organisations = [...new Set([ownOrganisationId, ...others])].slice(0, MOST_CARRIERS);
  const lists = await Promise.all(
    organisations.map(async (organisationId) => {
      const [{ name }, members] = await Promise.all([
        api.organisation(organisationId, signal),
        membersOf(staff, organisationId, signal),
      ]);
      return members
        .filter(({ role, status }) => role === "rider" && status === "active")
        .map((one) => ({
          id: one.user_id,
          name: one.full_name,
          detail: name,
          phoneEnd: one.phone?.slice(-DIGITS) ?? null,
          canFetchCodes: !isWhole || working.has(one.user_id),
        }));
    }),
  );
  const once = new Map(lists.flat().map((one) => [one.id, one]));
  return [...once.values()].sort((a, b) => a.name.localeCompare(b.name));
}
