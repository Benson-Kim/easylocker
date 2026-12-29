import type { NotAsked } from "@easylocker/contracts";

import type { ApiClient } from "../../lib/api/client";
import { moneyFromApi } from "../../lib/format/amount";
import type { Money } from "../../lib/format/values";
import type { ParcelDetailPort, ParcelDetails } from "./port";

type ParcelDto = Awaited<ReturnType<ApiClient["parcel"]>>;

const instant = (value: string | null) => (value === null ? null : Date.parse(value));
const due = (money: Money) => (money.minor > 0 ? money : null);

export function parcelDetails(answer: ParcelDto): ParcelDetails {
  const { destination, price, size } = answer;
  const { currency } = price;
  return {
    id: answer.id,
    version: answer.version,
    asOf: Date.parse(answer.as_of),
    trackingNumber: answer.tracking_number,
    status: answer.status,
    service: answer.service,
    bookedAt: Date.parse(answer.created_at),
    recipient: {
      name: answer.recipient.name,
      phone: answer.recipient.phone ?? "",
      email: answer.recipient.email,
    },
    destination: {
      kind: destination.kind,
      name: destination.name,
      address: destination.address,
      place: destination.location && {
        area: destination.location.area,
        status: destination.location.status,
        hours: destination.location.opening_hours,
      },
    },
    size: {
      lengthMm: size.length_mm,
      widthMm: size.width_mm,
      heightMm: size.height_mm,
      weightG: size.weight_g,
    },
    contents: answer.contents,
    declaredValue:
      answer.declared_value === null ? null : moneyFromApi(answer.declared_value, currency),
    payOnDelivery: due(moneyFromApi(answer.pay_on_delivery, currency)),
    payOnDeliveryStatus: answer.pay_on_delivery_status,
    price: {
      total: moneyFromApi(price.total, currency),
      lines: price.lines.map(({ label, amount }) => ({
        kind: label,
        amount: moneyFromApi(amount, currency),
      })),
    },
    handoffs: answer.handoffs.map((handoff) => ({
      movement: handoff.movement,
      from: handoff.from_party,
      to: handoff.to_party,
      occurredAt: Date.parse(handoff.occurred_at),
      recordedAt: Date.parse(handoff.recorded_at),
      isUnconfirmed: handoff.unconfirmed,
      isOnPaper: handoff.on_paper,
      isCorrection: handoff.correction_id !== null,
      correctionId: handoff.correction_id,
    })),
    hasEarlierHandoffs: answer.has_earlier_handoffs,
    pickupDeadline: instant(answer.pickup_deadline),
    deadlinePausedSince: instant(answer.deadline_paused_since),
    failedAttempts: answer.failed_attempts,
    cancellation: answer.cancel_reason && {
      reason: answer.cancel_reason,
      note: answer.cancel_note,
    },
    canCancel: answer.can_cancel,
    refundOnCancel: null,
    canRequestReturn: answer.can_request_return,
    askedBack: answer.return_asked_by && {
      by: answer.return_asked_by,
      staffReason: answer.return_staff_reason,
    },
    needsContentsCheck: answer.contents_check_required,
    isDroppedOff: answer.drop_off_location_id !== null,
    collectedFrom: answer.pickup_area,
  };
}

export function parcelDetailAdapter(api: ApiClient): ParcelDetailPort {
  return {
    load: async (parcelId, signal) => parcelDetails(await api.parcel(parcelId, signal)),
    cancel: ({ parcelId, version, reason, note, willPayBack }, key) =>
      api.cancelParcel(
        parcelId,
        { version, reason, ...(note ? { note } : {}), will_pay_back: willPayBack },
        key,
      ),
    keepPlace: async ({ parcelId }, key) => ({
      keptUntil: Date.parse((await api.keepPlace(parcelId, key)).kept_until),
    }),
    requestReturn: ({ parcelId, version, willPayBack }, key) =>
      api.requestReturn(parcelId, { version, will_pay_back: willPayBack }, key),
    denyAsking: ({ parcelId }, key) =>
      api.write<NotAsked>("POST", `/parcels/${encodeURIComponent(parcelId)}/return/not-asked`, key),
  };
}
