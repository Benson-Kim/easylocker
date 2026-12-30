import type { ApiClient } from "../../lib/api/client";
import { staffApi } from "../../lib/api/staffApi";
import type { NoticesPort } from "./port";

const PAGE_SIZE = 20;

export function noticesAdapter(api: ApiClient): NoticesPort {
  const staff = staffApi(api);
  return {
    list: async (isSeen, cursor, signal) => {
      const page = await staff.staffNotices({ seen: isSeen, limit: PAGE_SIZE, cursor }, signal);
      return {
        asOf: Date.parse(page.as_of),
        notices: page.items.map((item) => ({
          id: item.id,
          version: item.version,
          kind: item.kind,
          personId: item.person_id,
          personName: item.person_name,
          canPutAway: item.can_put_away,
          requestId: item.request_id,
          at: Date.parse(item.created_at),
          seen:
            item.seen_at === null
              ? null
              : { by: item.seen_by, byName: item.seen_by_name, at: Date.parse(item.seen_at) },
        })),
        nextCursor: page.next_cursor,
      };
    },
    see: ({ id, version }, key) => staff.seeStaffNotice(id, { version }, key),
  };
}
