import type { StaffNoticeKind } from "@easylocker/contracts";

export type NoticeKind = StaffNoticeKind;

export interface StaffNotice {
  id: string;
  version: number;
  kind: NoticeKind;
  personId: string;
  personName: string;
  /** Leads to who was given which role, and why. */
  /** False for whoever took part in it. */
  canPutAway: boolean;
  requestId: string | null;
  at: number;
  seen: { by: string | null; byName: string | null; at: number } | null;
}

export interface NoticePage {
  asOf: number;
  notices: readonly StaffNotice[];
  nextCursor: string | null;
}

export interface Seen {
  id: string;
  version: number;
}

/** Every call rejects with ApiFailure. */
export interface NoticesPort {
  list: (isSeen: boolean, cursor: string | null, signal: AbortSignal) => Promise<NoticePage>;
  see: (seen: Seen, key: string) => Promise<unknown>;
}
