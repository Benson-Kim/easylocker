import { formatMoney, formatTrackingNumber, type TimeFormat } from "../../lib/format/values";
import type { MessageKey, Translator } from "../../lib/i18n/translate";
import type { StatusDomain } from "../../lib/status/registry";
import type { Destination, ParcelFilters, ParcelSummary, UnsentBooking } from "./port";

const MINUTE = 60_000;
export const LIST_STALE_AFTER = 15 * MINUTE;

export const noFilters: ParcelFilters = {
  search: "",
  statuses: [],
  destinations: [],
  bookedFrom: null,
  bookedTo: null,
  needsAttention: false,
};

export function isFiltered(filters: ParcelFilters): boolean {
  return filters.search.trim() !== "" || filters.needsAttention || filterCount(filters) > 0;
}

/** How many of the filters behind the button are in use. */
export function filterCount(filters: ParcelFilters): number {
  const { statuses, destinations, bookedFrom, bookedTo } = filters;
  return [statuses.length > 0, destinations.length > 0, bookedFrom || bookedTo].filter(Boolean)
    .length;
}

export interface ParcelRow {
  key: string;
  href: string;
  /** Null until the server accepts the booking. */
  code: string | null;
  recipient: string;
  destination: string;
  status: { domain: StatusDomain; code: string };
  /** When it was booked, or saved on this device. */
  date: string;
  note: string | null;
  /** Empty when the recipient pays nothing. */
  payOnDelivery: string;
}

const destinationWords: Record<Destination["kind"], MessageKey> = {
  locker: "parcels.destination.locker",
  door: "parcels.destination.door",
  point: "parcels.destination.point",
};
const destinationKinds: Record<Destination["kind"], MessageKey> = {
  locker: "destination.locker",
  door: "destination.door",
  point: "destination.point",
};

type Words = Pick<Translator, "t">;

export function describeDestination({ kind, place }: Destination, { t }: Words): string {
  return place ? t(destinationWords[kind], { place }) : t(destinationKinds[kind]);
}

const unsentNotes: Record<UnsentBooking["state"], MessageKey> = {
  NOT_SENT: "parcels.unsent.needsPrice",
  SENDING: "parcels.unsent.sending",
  NO_REPLY: "parcels.unsent.noReply",
  REFUSED: "parcels.unsent.refused",
};

export function unsentRow(booking: UnsentBooking, words: Words, format: TimeFormat): ParcelRow {
  return {
    key: booking.key,
    href: booking.href,
    code: null,
    recipient: booking.recipientName || words.t("parcels.unsent.noName"),
    destination: describeDestination(booking.destination, words),
    status: { domain: "sync", code: booking.state },
    date: words.t("parcels.savedAt", { time: format.time(booking.savedAt) }),
    note: words.t(unsentNotes[booking.state]),
    payOnDelivery: booking.payOnDelivery ? formatMoney(booking.payOnDelivery) : "",
  };
}

export function parcelRow(parcel: ParcelSummary, words: Words, format: TimeFormat): ParcelRow {
  return {
    key: parcel.id,
    href: `/parcels/${encodeURIComponent(parcel.id)}`,
    code: formatTrackingNumber(parcel.trackingNumber),
    recipient: parcel.recipientName,
    destination: describeDestination(parcel.destination, words),
    status: {
      domain: "parcel",
      code: parcel.deliveryUnconfirmed ? "UNKNOWN" : parcel.status,
    },
    date: words.t("parcels.bookedOn", { date: format.date(parcel.bookedAt) }),
    note: parcel.deliveryUnconfirmed ? words.t("parcels.noDeliveryResult") : null,
    payOnDelivery: parcel.payOnDelivery ? formatMoney(parcel.payOnDelivery) : "",
  };
}
