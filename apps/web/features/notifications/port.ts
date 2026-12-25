import type { Money } from "../../lib/format/values";

export const NOTIFICATION_KINDS = [
  "PAYMENT_CLAIMED",
  "OUT_FOR_DELIVERY",
  "IN_LOCKER",
  "AT_POINT",
  "DELIVERED",
  "RETURNING",
] as const;
export type NotificationKind = (typeof NOTIFICATION_KINDS)[number];

export interface SellerNotification {
  id: string;
  kind: NotificationKind;
  at: number;
  isRead: boolean;
  parcelId: string;
  trackingNumber: string;
  recipientName: string;
  place: string | null;
  amount: Money | null;
  pickupDeadline: number | null;
}

export interface NotificationPage {
  asOf: number;
  notifications: readonly SellerNotification[];
  /** Over every page, not only this one. */
  unread: number;
  nextCursor: string | null;
}

/** The server keeps no such list yet, so there is no adapter. Every call rejects with ApiFailure. */
export interface NotificationsPort {
  load: (cursor: string | null, signal: AbortSignal) => Promise<NotificationPage>;
  /** `until` is the time of the list on screen, so nothing newer is marked unseen. */
  markAllRead: (request: { until: number }, key: string) => Promise<unknown>;
}
