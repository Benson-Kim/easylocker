import type { ApiClient } from "../../lib/api/client";
import type { ReturnedParcel, ReturnsPort, ReturnStatus, ReturnView } from "./port";

const PAGE_SIZE = 25;
const coming: readonly ReturnStatus[] = ["EXPIRED", "RETURNING", "IN_CUSTODY"];

const statuses: Record<ReturnView, readonly ReturnStatus[]> = {
  coming,
  returned: ["RETURNED"],
  all: [...coming, "RETURNED"],
};

const isReturn = (status: string): status is ReturnStatus =>
  statuses.all.some((one) => one === status);

export function returnsAdapter(api: ApiClient): ReturnsPort {
  return {
    load: async (view, cursor, signal) => {
      const answer = await api.parcels(
        { limit: PAGE_SIZE, cursor, status: [...statuses[view]] },
        signal,
      );
      return {
        asOf: Date.parse(answer.as_of),
        nextCursor: answer.next_cursor,
        parcels: answer.items.flatMap(
          ({ id, tracking_number, recipient_name, status }): ReturnedParcel[] =>
            isReturn(status)
              ? [
                  {
                    id,
                    trackingNumber: tracking_number,
                    recipientName: recipient_name,
                    status,
                    reason: null,
                    place: null,
                  },
                ]
              : [],
        ),
      };
    },
  };
}
