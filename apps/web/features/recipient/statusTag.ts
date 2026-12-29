import type { Tone } from "../../theme/tokens";
import type { IconName } from "./icons";
import { PARCEL_STATUSES, type ParcelStatus, type ReportStatus, type SellerPayment } from "./port";

export interface Look {
  tone: Tone;
  icon: IconName;
}

export const parcelLooks: Readonly<Record<ParcelStatus, Look>> = {
  BOOKED: { tone: "neutral", icon: "form" },
  READY: { tone: "moving", icon: "inbox" },
  IN_TRANSIT: { tone: "moving", icon: "truck" },
  AT_HUB: { tone: "moving", icon: "hub" },
  OUT_FOR_DELIVERY: { tone: "moving", icon: "send" },
  AT_POINT: { tone: "collect", icon: "shop" },
  DELIVERED: { tone: "done", icon: "done" },
  DISPUTED: { tone: "attention", icon: "flag" },
  EXPIRED: { tone: "attention", icon: "hourglass" },
  RETURNING: { tone: "moving", icon: "goingBack" },
  RETURNED: { tone: "neutral", icon: "arrivedBack" },
  IN_CUSTODY: { tone: "attention", icon: "pause" },
  CANCELLED: { tone: "neutral", icon: "stop" },
  LOST: { tone: "failed", icon: "hidden" },
  DAMAGED: { tone: "failed", icon: "damaged" },
  DISPOSED: { tone: "neutral", icon: "remove" },
  UNKNOWN: { tone: "unknown", icon: "question" },
};

/** A status this page has never heard of is unknown, not a blank. */
export const knownStatus = (status: string): ParcelStatus =>
  PARCEL_STATUSES.find((one) => one === status) ?? "UNKNOWN";

export const statusTag = (status: ParcelStatus): Look => parcelLooks[status];

export const reportLooks: Readonly<Record<ReportStatus, Look>> = {
  OPEN: { tone: "neutral", icon: "inbox" },
  IN_PROGRESS: { tone: "moving", icon: "search" },
  WAITING_FOR_YOU: { tone: "attention", icon: "warning" },
  ANSWERED: { tone: "done", icon: "message" },
  CLOSED: { tone: "neutral", icon: "done" },
  UNKNOWN: { tone: "unknown", icon: "question" },
};

export const paymentLooks: Readonly<Record<Exclude<SellerPayment["status"], "WAIVED">, Look>> = {
  EXPECTED: { tone: "neutral", icon: "wallet" },
  CLAIMED_PAID: { tone: "attention", icon: "message" },
  CONFIRMED: { tone: "done", icon: "done" },
  DISPUTED: { tone: "attention", icon: "warning" },
};
