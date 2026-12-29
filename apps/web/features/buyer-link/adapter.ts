import type { ApiClient } from "../../lib/api/client";
import { withoutPhones } from "../../lib/format/phonesInText";
import type { BuyerLinkPort } from "./port";

const OVER = ["DELIVERED", "RETURNED", "CANCELLED", "LOST", "DAMAGED", "DISPOSED"];

export function buyerLinkAdapter(api: ApiClient): BuyerLinkPort {
  return {
    load: async (parcelId, signal) => {
      const { as_of, recipient, contents, status } = await api.parcel(parcelId, signal);
      return {
        asOf: Date.parse(as_of),
        buyerName: withoutPhones(recipient.name),
        contents: withoutPhones(contents),
        isOver: OVER.includes(status),
      };
    },
    make: async (parcelId, key) => {
      const { link_token, expires_at } = await api.makeBuyerLink(parcelId, key);
      return { token: link_token, worksUntil: Date.parse(expires_at) };
    },
  };
}
