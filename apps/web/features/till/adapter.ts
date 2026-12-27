import type { ApiClient } from "../../lib/api/client";
import type { Till, TillPort } from "./port";

type TillDto = Awaited<ReturnType<ApiClient["till"]>>;

function tillOf({ as_of, version, till, changed_at }: TillDto): Till {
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
        payee: null,
        pay_on_delivery_available: true,
      });
    },
  };
}
