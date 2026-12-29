import type { ApiClient } from "../../lib/api/client";
import { moneyFromApi } from "../../lib/format/amount";
import type {
  Answered,
  DuePayment,
  GivenAnswer,
  PayeeTill,
  PaymentStatus,
  PayOnDeliveryPort,
} from "./port";

const PAGE_SIZE = 25;
const DIGITS_SHOWN = 2;

/** One list to the reader, in the order it matters to them. The server is asked for each in turn. */
const groups: readonly (readonly PaymentStatus[])[] = [
  ["CLAIMED_PAID"],
  ["EXPECTED"],
  ["CONFIRMED", "DISPUTED", "WAIVED"],
];

type PaymentDto = Awaited<ReturnType<ApiClient["payments"]>>["items"][number];
type AnsweredDto = Awaited<ReturnType<ApiClient["confirmPayment"]>>;

export interface PaymentReader {
  personId: string;
  /** Whether this person may see the whole till. */
  seesTill: boolean;
}

const instant = (value: string | null) => (value === null ? null : Date.parse(value));

function tillFor(number: string | null, { seesTill }: PaymentReader): PayeeTill | null {
  if (number === null) return null;
  return seesTill ? { number } : { endsIn: number.slice(-DIGITS_SHOWN) };
}

function answerIn(item: PaymentDto, { personId }: PaymentReader): GivenAnswer | null {
  const given = (at: string | null, by: string | null): GivenAnswer | null =>
    at === null
      ? null
      : {
          at: Date.parse(at),
          by: by === null ? null : by === personId ? "you" : "colleague",
          reason: null,
          note: null,
        };
  switch (item.status) {
    case "CONFIRMED":
      return given(item.confirmed_at, item.confirmed_by);
    case "DISPUTED":
      return given(item.disputed_at, item.disputed_by);
    case "WAIVED": {
      const waived = given(item.waived_at, item.waived_by);
      return waived && { ...waived, reason: item.waive_reason, note: item.waive_note };
    }
    default:
      return null;
  }
}

function duePayment(item: PaymentDto, reader: PaymentReader): DuePayment {
  const isWaiting = item.status === "CLAIMED_PAID";
  return {
    parcelId: item.parcel_id,
    version: item.version,
    status: item.status,
    trackingNumber: item.tracking_number,
    recipientName: item.recipient_name,
    amount: moneyFromApi(item.amount, item.currency),
    till: tillFor(item.payee_till, reader),
    bookedAt: Date.parse(item.created_at),
    claimedAt: instant(item.claimed_at),
    pausedSince: isWaiting ? instant(item.recipient_told_at) : null,
    answer: answerIn(item, reader),
  };
}

const answeredAt = ({ confirmed_at, disputed_at, waived_at, as_of }: AnsweredDto) =>
  Date.parse(waived_at ?? disputed_at ?? confirmed_at ?? as_of);

function answered(answer: AnsweredDto): Answered {
  return { version: answer.version, status: answer.status, at: answeredAt(answer) };
}

interface Place {
  group: number;
  cursor: string | null;
}

function placeOf(cursor: string | null): Place {
  const [group = "0", ...rest] = (cursor ?? "").split(":");
  return { group: Number(group), cursor: rest.join(":") || null };
}

const cursorOf = ({ group, cursor }: Place) => `${group}:${cursor ?? ""}`;

export function payOnDeliveryAdapter(api: ApiClient, reader: PaymentReader): PayOnDeliveryPort {
  const hasTill = (signal: AbortSignal) =>
    api.till(signal).then(
      ({ pay_on_delivery_available }) => pay_on_delivery_available,
      () => null,
    );

  return {
    load: async (from, signal) => {
      let { group, cursor } = placeOf(from);
      let asOf = Number.POSITIVE_INFINITY;
      const found = new Map<string, DuePayment>();
      const ask = async (limit: number) => {
        const status = [...(groups[group] ?? [])];
        const answer = await api.payments({ status, limit, cursor }, signal);
        asOf = Math.min(asOf, Date.parse(answer.as_of));
        return answer;
      };
      while (group < groups.length && found.size < PAGE_SIZE) {
        const { items, next_cursor } = await ask(PAGE_SIZE - found.size);
        // Someone may answer between two of these questions. The later answer is the newer one.
        for (const item of items) found.set(item.parcel_id, duePayment(item, reader));
        cursor = next_cursor;
        if (cursor === null) group += 1;
      }
      // A full page that ends a group must not lead to an empty one.
      while (cursor === null && group < groups.length && (await ask(1)).items.length === 0) {
        group += 1;
      }
      return {
        asOf,
        payments: [...found.values()],
        nextCursor: group < groups.length ? cursorOf({ group, cursor }) : null,
        hasTill: found.size === 0 && from === null ? await hasTill(signal) : null,
      };
    },
    answer: async ({ parcelId, version, answer }, key) => {
      switch (answer.kind) {
        case "confirm":
          return answered(await api.confirmPayment(parcelId, { version }, key));
        case "dispute":
          return answered(await api.disputePayment(parcelId, { version }, key));
        case "waive": {
          const { reason, note } = answer;
          return answered(await api.waivePayment(parcelId, { version, reason, note }, key));
        }
      }
    },
    inClash: ({ clash }) => {
      const values = clash?.values as PaymentDto | undefined;
      const isPayment =
        typeof values?.parcel_id === "string" &&
        typeof values.status === "string" &&
        typeof values.amount === "string";
      return clash && isPayment ? duePayment({ ...values, version: clash.version }, reader) : null;
    },
  };
}
