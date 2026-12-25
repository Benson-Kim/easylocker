import type { ApiClient } from "../../lib/api/client";
import type { SellerHomePort } from "./port";

/** The server has no summary yet, so this asks only whether there is any parcel at all. */
export function sellerHomeAdapter(api: ApiClient): SellerHomePort {
  return {
    load: async (signal) => {
      const { as_of, items } = await api.parcels({ limit: 1 }, signal);
      return {
        asOf: Date.parse(as_of),
        hasParcels: items.length > 0,
        counts: null,
        feeBalance: null,
        claims: null,
      };
    },
  };
}
