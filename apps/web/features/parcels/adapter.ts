import type { ApiClient } from "../../lib/api/client";
import { moneyFromApi } from "../../lib/format/amount";
import { startOfDay, startOfNextDay } from "../../lib/format/days";
import type { Destination, ParcelListPort } from "./port";

const PAGE_SIZE = 25;

const kinds = {
  DOOR: "door",
  POINT: "point",
  LOCKER: "locker",
} as const satisfies Record<string, Destination["kind"]>;

type Query = Parameters<ApiClient["parcels"]>[0];

const instant = (at: number | null) => (at === null ? null : new Date(at).toISOString());

export function parcelListAdapter(api: ApiClient, timeZone: string): ParcelListPort {
  return {
    load: async (filters, cursor, signal) => {
      const { bookedFrom, bookedTo } = filters;
      const answer = await api.parcels(
        {
          limit: PAGE_SIZE,
          cursor,
          search: filters.search.trim() || null,
          status: [...filters.statuses] as NonNullable<Query["status"]>,
          destination_kind: [...filters.destinations],
          booked_from: instant(bookedFrom ? startOfDay(bookedFrom, timeZone) : null),
          booked_before: instant(bookedTo ? startOfNextDay(bookedTo, timeZone) : null),
          needs_attention: filters.needsAttention,
        },
        signal,
      );
      return {
        asOf: Date.parse(answer.as_of),
        nextCursor: answer.next_cursor,
        parcels: answer.items.map((item) => {
          const payOnDelivery = moneyFromApi(item.pay_on_delivery, item.currency);
          return {
            id: item.id,
            trackingNumber: item.tracking_number,
            recipientName: item.recipient_name,
            destination: { kind: kinds[item.destination.kind], place: item.destination.name },
            status: item.status,
            deliveryUnconfirmed: false,
            payOnDelivery: payOnDelivery.minor > 0 ? payOnDelivery : null,
            payOnDeliveryStatus: item.pay_on_delivery_status,
            bookedAt: Date.parse(item.created_at),
          };
        }),
      };
    },
  };
}
