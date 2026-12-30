import type { ProblemCode } from "../../lib/api/problem";
import type { SyncState } from "../../components/syncNotices";
import { moneyFromApi } from "../../lib/format/amount";
import type { Money } from "../../lib/format/values";
import { type Draft, draftState } from "../booking/drafts";
import {
  asPicked,
  type BookingForm,
  emptyForm,
  payOnDeliveryOf,
  withRecipient,
} from "../booking/model";
import type { DestinationKind } from "../booking/port";
import type { ParcelDetails } from "../parcel-detail/port";
import type { SavedRecipient } from "../recipients/port";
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

export function likeHref(parcelId: string): string {
  return `/book?${new URLSearchParams({ like: parcelId })}`;
}

export const buyerLinkHref = (parcelId: string) => `/parcels/${encodeURIComponent(parcelId)}/link`;
export const labelHref = (parcelId: string) => `/parcels/${encodeURIComponent(parcelId)}/label`;

const shown = (value: number, unitsPerOne: number) => String(value / unitsPerOne);

/**
 * A new booking that starts from an older parcel. What a person has to vouch for each time, and the
 * place whose room may have gone, are left open.
 */
export function formLike(parcel: ParcelDetails): BookingForm {
  const { recipient, size, destination, declaredValue, payOnDelivery: due } = parcel;
  return {
    ...emptyForm,
    name: recipient.name,
    phone: recipient.phone,
    phoneAgain: recipient.phone,
    email: recipient.email ?? "",
    ...asPicked({
      lengthCm: shown(size.lengthMm, 10),
      widthCm: shown(size.widthMm, 10),
      heightCm: shown(size.heightMm, 10),
      weightKg: shown(size.weightG, 1000),
    }),
    contents: parcel.contents,
    isDiscreet: parcel.isDiscreet,
    declaredValue: declaredValue ? shown(declaredValue.minor, 100) : "",
    kind: destination.kind,
    toArea: destination.address?.area ?? "",
    address: destination.address?.text ?? "",
    landmark: destination.address?.landmark ?? "",
    payOnDelivery: due ? shown(due.minor, 100) : "",
  };
}

/** A new booking to someone who is saved, at their door when that is known. */
export function formTo({ address, ...recipient }: SavedRecipient): BookingForm {
  const form = withRecipient(emptyForm, recipient);
  return address
    ? {
        ...form,
        kind: "DOOR",
        toArea: address.area,
        address: address.text,
        landmark: address.landmark ?? "",
      }
    : form;
}

function payOnDelivery(draft: Draft, isOffered: boolean | null): Money | null {
  // What was sent stays as it was sent. A draft is shown with what will really be asked for.
  const due =
    draft.attempt?.request.payOnDelivery ??
    payOnDeliveryOf(draft.form, { payOnDelivery: isOffered });
  const amount = moneyFromApi(due, DRAFT_CURRENCY);
  return amount.minor > 0 ? amount : null;
}

const states = {
  needsPrice: "NOT_SENT",
  noReply: "NO_REPLY",
  refused: "REFUSED",
} as const;

/** The bookings on this device as rows of the parcel list, newest first. */
export function unsentBookings(
  drafts: readonly Draft[],
  sending: string | null,
  offersPayOnDelivery: boolean | null,
): UnsentBooking[] {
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
        payOnDelivery: payOnDelivery(draft, offersPayOnDelivery),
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

const PHONE_REFUSALS = new Set<ProblemCode>(["phone_not_confirmed", "invalid_phone"]);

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
