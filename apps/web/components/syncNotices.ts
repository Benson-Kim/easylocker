import type { NoticeTone } from "./Notice";

export type DeviceKind = "phone" | "computer";

export interface SyncState {
  online: boolean;
  /** Bookings saved on this device and not sent. */
  waiting: number;
  sending: { done: number; total: number } | null;
  sent: { count: number; at: number } | null;
  refused: RefusedBookings | null;
  /** Bookings sent without any reply. They may or may not have arrived. */
  noReply: number;
  /** Bookings on this device for this person's other organisations. */
  elsewhere?: number;
  lastSyncedAt: number | null;
}

export interface RefusedBookings {
  count: number;
  fix: "recipientPhone" | "other";
  reference: string | null;
}

export type SyncNotice =
  | { kind: "offlineNothingWaiting"; tone: NoticeTone }
  | { kind: "offlineWaiting"; tone: NoticeTone; waiting: number }
  | { kind: "sending"; tone: NoticeTone; done: number; total: number }
  | { kind: "sent"; tone: NoticeTone; count: number; at: number }
  | { kind: "refused"; tone: NoticeTone; refused: RefusedBookings }
  | { kind: "noReply"; tone: NoticeTone; count: number };

/** Every fact that applies, worst first. One never hides another. */
export function syncNotices(state: SyncState): SyncNotice[] {
  const notices: SyncNotice[] = [];
  if (!state.online) {
    notices.push(
      state.waiting > 0
        ? { kind: "offlineWaiting", tone: "attention", waiting: state.waiting }
        : { kind: "offlineNothingWaiting", tone: "attention" },
    );
  }
  if (state.refused && state.refused.count > 0) {
    notices.push({ kind: "refused", tone: "failed", refused: state.refused });
  }
  if (state.noReply > 0) notices.push({ kind: "noReply", tone: "unknown", count: state.noReply });
  if (state.online && state.sending) {
    notices.push({ kind: "sending", tone: "moving", ...state.sending });
  }
  const isSettled = notices.length === 0 && state.waiting === 0;
  if (isSettled && state.sent) notices.push({ kind: "sent", tone: "done", ...state.sent });
  return notices;
}

/** Everything that exists only on this device and would be lost by signing out. */
export function unsentCount(state: SyncState): number {
  const stillSending = state.sending ? state.sending.total - state.sending.done : 0;
  const { waiting, noReply, refused, elsewhere = 0 } = state;
  return waiting + stillSending + noReply + (refused?.count ?? 0) + elsewhere;
}
