import type { SyncState } from "../../components/syncNotices";
import { moneyFromApi } from "../../lib/format/amount";
import type { Money } from "../../lib/format/values";
import { type Draft, draftState } from "../booking/drafts";
import { payOnDeliveryOf } from "../booking/model";
import type { DestinationKind } from "../booking/port";
import type { UnsentBooking } from "../parcels/port";

const DRAFT_CURRENCY = "KES";

const kinds = {
  DOOR: "door",
  POINT: "point",
  LOCKER: "locker",
} as const satisfies Record<DestinationKind, UnsentBooking["destination"]["kind"]>;

export function draftHref(draftId: string): string {
  return `/book?${new URLSearchParams({ draft: draftId })}`;
}

function payOnDelivery(draft: Draft): Money | null {
  const currency = draft.attempt?.price.currency ?? DRAFT_CURRENCY;
  const amount = moneyFromApi(payOnDeliveryOf(draft.form), currency);
  return amount.minor > 0 ? amount : null;
}

const states = {
  needsPrice: "NOT_SENT",
  noReply: "NO_REPLY",
  refused: "REFUSED",
} as const;

/** The bookings on this device as rows of the parcel list, newest first. */
export function unsentBookings(drafts: readonly Draft[], sending: string | null): UnsentBooking[] {
  return [...drafts]
    .sort((a, b) => b.savedAt - a.savedAt)
    .map((draft) => {
      const { form } = draft;
      return {
        key: draft.id,
        href: draftHref(draft.id),
        recipientName: form.name.trim(),
        destination: {
          kind: kinds[form.kind],
          place: (form.kind === "DOOR" ? form.toArea.trim() : form.place?.name) || null,
        },
        payOnDelivery: payOnDelivery(draft),
        savedAt: draft.savedAt,
        state: draft.id === sending ? "SENDING" : states[draftState(draft)],
      };
    });
}

export interface SyncFacts {
  online: boolean;
  drafts: readonly Draft[];
  sending: string | null;
  sent: { count: number; at: number } | null;
  elsewhere: number;
  lastSyncedAt: number | null;
}

const PHONE_REFUSALS = new Set(["phone_not_confirmed", "invalid_phone"]);

export function firstRefused(drafts: readonly Draft[]): Draft | null {
  return drafts.find((draft) => draftState(draft) === "refused") ?? null;
}

export function syncState(facts: SyncFacts): SyncState {
  const { online, drafts, sending, sent, elsewhere, lastSyncedAt } = facts;
  const others = drafts.filter(({ id }) => id !== sending);
  const count = (state: ReturnType<typeof draftState>) =>
    others.filter((draft) => draftState(draft) === state).length;
  const refused = firstRefused(others)?.refusal ?? null;
  return {
    online,
    waiting: count("needsPrice"),
    sending: sending === null ? null : { done: 0, total: 1 },
    sent,
    refused: refused && {
      count: count("refused"),
      fix: PHONE_REFUSALS.has(refused.code) ? "recipientPhone" : "other",
      reference: refused.reference,
    },
    noReply: count("noReply"),
    elsewhere,
    lastSyncedAt,
  };
}
