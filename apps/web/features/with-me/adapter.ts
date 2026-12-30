import type { ObjectionView, PutDownPage as PageDto } from "@easylocker/contracts";

import type { ApiClient } from "../../lib/api/client";
import type { WithMePort } from "./port";

const PAGE_SIZE = 20;
const ANSWERS = [
  "record_found",
  "seen_there",
  "found_elsewhere",
  "our_mistake",
  "not_found",
] as const;
const AS = ["RIDER", "LOCATION", "SELLER"] as const;

export function withMeAdapter(api: ApiClient): WithMePort {
  return {
    list: async (cursor, signal) => {
      const page = await api.read<PageDto>("/account/corrections", signal, {
        limit: PAGE_SIZE,
        cursor,
      });
      return {
        asOf: Date.parse(page.as_of),
        version: 0,
        parcels: page.items.map((one) => ({
          id: one.id,
          parcelEndsIn: one.parcel_ends_in,
          as: AS.find((as) => as === one.to_kind) ?? "RIDER",
          happenedAt: Date.parse(one.happened_at),
          writtenAt: Date.parse(one.applied_at),
          objection:
            one.objection === null ? null : one.objection === "resolved" ? "looked" : "waiting",
          answer: ANSWERS.find((known) => known === one.answer) ?? null,
        })),
        nextCursor: page.next_cursor,
      };
    },
    object: ({ id }, key) =>
      api.write<ObjectionView>(
        "POST",
        `/custody-corrections/${encodeURIComponent(id)}/objection`,
        key,
      ),
  };
}
