import type { ApiClient } from "../../lib/api/client";
import type { Till, TillPort } from "./port";

type TillDto = Awaited<ReturnType<ApiClient["till"]>>;

/** The part of the answer that this page is about. */
type TillNow = Pick<TillDto, "as_of" | "version" | "till" | "changed_at">;

function tillOf({ as_of, version, till, changed_at }: TillNow): Till {
  return {
    asOf: Date.parse(as_of),
    version,
    number: till,
    changedAt: changed_at === null ? null : Date.parse(changed_at),
  };
}

export function tillAdapter(api: ApiClient): TillPort {
  return {
    read: async (signal) => tillOf(await api.till(signal)),
    set: async ({ version, number }, key) =>
      tillOf(await api.setTill({ version, till: number }, key)),
    inClash: ({ clash }) => {
      if (!clash) return null;
      const { till, as_of, changed_at } = clash.values as Partial<TillDto>;
      if (typeof till !== "string") return null;
      const changedAt = changed_at ?? clash.saved_at;
      return tillOf({
        till,
        version: clash.version,
        as_of: as_of ?? changedAt ?? "",
        changed_at: changedAt,
      });
    },
  };
}
