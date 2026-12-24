import { formatMoney, formatTrackingNumber, type TimeFormat } from "../../lib/format/values";
import type { MessageKey, Translator } from "../../lib/i18n/translate";
import type { StatusDomain } from "../../lib/status/registry";
import type { Destination, ParcelSummary, UnsentBooking } from "./port";

const MINUTE = 60_000;
export const LIST_STALE_AFTER = 15 * MINUTE;

export interface ParcelRow {
  key: string;
  href: string;
  /** Null until the server accepts the booking. */
  code: string | null;
  recipient: string;
  destination: string;
  status: { domain: StatusDomain; code: string };
  savedAt: string | null;
  note: string | null;
  fee: string;
}

const destinationWords: Record<Destination["kind"], MessageKey> = {
  locker: "parcels.destination.locker",
  door: "parcels.destination.door",
  point: "parcels.destination.point",
};

type Words = Pick<Translator, "t">;

function describeDestination({ kind, place }: Destination, { t }: Words): string {
  return t(destinationWords[kind], { place });
}

export function unsentRow(booking: UnsentBooking, words: Words, format: TimeFormat): ParcelRow {
  return {
    key: booking.key,
    href: `/bookings/${encodeURIComponent(booking.key)}`,
    code: null,
    recipient: booking.recipientName,
    destination: describeDestination(booking.destination, words),
    status: { domain: "sync", code: booking.state },
    savedAt: words.t("parcels.savedAt", { time: format.time(booking.savedAt) }),
    note: null,
    fee: formatMoney(booking.fee),
  };
}

export function parcelRow(parcel: ParcelSummary, words: Words): ParcelRow {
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
    savedAt: null,
    note: parcel.deliveryUnconfirmed ? words.t("parcels.noDeliveryResult") : null,
    fee: formatMoney(parcel.fee),
  };
}
