import {
  formatMoney,
  formatTrackingNumber,
  type Money,
  type TimeFormat,
} from "../../lib/format/values";
import type { MessageKey, Translator } from "../../lib/i18n/translate";
import type { ParcelView } from "../../lib/navigation/parcelViews";
import { hasEnded } from "../../lib/status/parcelStates";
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

const viewFilters: Record<ParcelView, Partial<ParcelFilters>> = {
  attention: { needsAttention: true },
  transit: { statuses: ["IN_TRANSIT", "AT_HUB", "OUT_FOR_DELIVERY"] },
  waiting: { statuses: ["AT_POINT", "IN_LOCKER"] },
  delivered: { statuses: ["DELIVERED"] },
};

export function filtersFor(view: ParcelView): ParcelFilters {
  return { ...noFilters, ...viewFilters[view] };
}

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
  /** When it was booked, or saved on this device. The line says which. */
  date: string;
  dateLine: string;
  note: string | null;
  /** Empty when the recipient pays nothing. */
  payOnDelivery: string;
  recipientPays: string;
  /** What became of that payment. Null when there is nothing to say about it. */
  payment: string | null;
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

function payment(amount: Money | null, { t }: Words) {
  const payOnDelivery = amount ? formatMoney(amount) : "";
  return {
    payOnDelivery,
    recipientPays: payOnDelivery ? t("parcels.recipientPays", { amount: payOnDelivery }) : "",
  };
}

export function unsentRow(booking: UnsentBooking, words: Words, format: TimeFormat): ParcelRow {
  const saved = words.t("parcels.savedAt", { time: format.time(booking.savedAt) });
  return {
    key: booking.key,
    href: booking.href,
    code: null,
    recipient: booking.recipientName || words.t("parcels.unsent.noName"),
    destination: describeDestination(booking.destination, words),
    status: { domain: "sync", code: booking.state },
    date: saved,
    dateLine: saved,
    note: words.t(unsentNotes[booking.state]),
    payment: null,
    ...payment(booking.payOnDelivery, words),
  };
}

export function parcelRow(parcel: ParcelSummary, words: Words, format: TimeFormat): ParcelRow {
  const date = format.date(parcel.bookedAt);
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
    date,
    dateLine: words.t("parcels.bookedOn", { date }),
    note: parcel.deliveryUnconfirmed
      ? words.t("parcels.noDeliveryResult")
      : parcel.payOnDeliveryStatus === "CLAIMED_PAID" && !hasEnded(parcel.status)
        ? words.t("parcels.checkPayment")
        : null,
    payment: parcel.payOnDeliveryStatus,
    ...payment(parcel.payOnDelivery, words),
  };
}

/** Days are written so that the earlier one also comes first as text. */
export const isTurnedRound = ({ bookedFrom, bookedTo }: ParcelFilters) =>
  bookedFrom !== null && bookedTo !== null && bookedFrom > bookedTo;

/** Why the list has no rows although it is not a new seller's. */
export function noMatchWords(filters: ParcelFilters, { t }: Words) {
  const search = filters.search.trim();
  if (isTurnedRound(filters)) {
    return { title: t("parcels.turnedRound.title"), body: t("parcels.turnedRound.body") };
  }
  if (filters.needsAttention && !search && filterCount(filters) === 0) {
    return { title: t("parcels.attention.none.title"), body: t("parcels.attention.none.body") };
  }
  return {
    title: search ? t("parcels.noMatchFor.title", { search }) : t("parcels.noMatch.title"),
    body: t("parcels.noMatch.body"),
  };
}
