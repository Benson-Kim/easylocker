import type { ApiClient } from "../../lib/api/client";
import { placeLine } from "../../lib/format/place";
import type { LabelPort } from "./port";

export function labelAdapter(api: ApiClient): LabelPort {
  return {
    load: async (parcelId, signal) => {
      const { as_of, tracking_number, recipient, destination, size, status } = await api.parcel(
        parcelId,
        signal,
      );
      const { address, location, name } = destination;
      const parts = address
        ? [address.area, address.text, address.landmark]
        : [name, location?.area];
      return {
        asOf: Date.parse(as_of),
        trackingNumber: tracking_number,
        recipient: { name: recipient.name, phone: recipient.phone },
        destination: { kind: destination.kind, words: placeLine(...parts) },
        size: {
          lengthMm: size.length_mm,
          widthMm: size.width_mm,
          heightMm: size.height_mm,
          weightG: size.weight_g,
        },
        isWithSeller: status === "BOOKED" || status === "READY",
      };
    },
  };
}
