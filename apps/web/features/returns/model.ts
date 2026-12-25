import { formatTrackingNumber } from "../../lib/format/values";
import type { MessageKey, Translator } from "../../lib/i18n/translate";
import type { ReturnedParcel, ReturnReason, ReturnStatus } from "./port";

type Words = Pick<Translator, "t">;

export interface ReturnRow {
  key: string;
  href: string;
  code: string;
  recipient: string;
  status: ReturnStatus;
  /** Empty when nobody told us. */
  why: string;
  place: string;
  toDo: string;
}

const reasons: Record<ReturnReason, MessageKey> = {
  NOT_COLLECTED: "returns.reason.NOT_COLLECTED",
  REFUSED: "returns.reason.REFUSED",
  SELLER_ASKED: "returns.reason.SELLER_ASKED",
};

const toDo: Record<ReturnStatus, MessageKey> = {
  EXPIRED: "returns.toDo.EXPIRED",
  RETURNING: "returns.toDo.RETURNING",
  IN_CUSTODY: "returns.toDo.IN_CUSTODY",
  RETURNED: "returns.toDo.RETURNED",
};

export function returnRow(parcel: ReturnedParcel, { t }: Words): ReturnRow {
  const { id, status } = parcel;
  // A parcel expires for one reason only, so this one is known even when it is not sent.
  const reason = parcel.reason ?? (status === "EXPIRED" ? "NOT_COLLECTED" : null);
  return {
    key: id,
    href: `/parcels/${encodeURIComponent(id)}`,
    code: formatTrackingNumber(parcel.trackingNumber),
    recipient: parcel.recipientName,
    status,
    why: reason ? t(reasons[reason]) : "",
    place: parcel.place ?? "",
    toDo: t(toDo[status]),
  };
}
