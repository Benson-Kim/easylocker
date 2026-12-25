import type { WriteTrouble } from "../../components/WriteProblem";
import type { MutationState } from "../../lib/api/useMutation";
import { formatMoney, formatTrackingNumber, type TimeFormat } from "../../lib/format/values";
import type { Translator } from "../../lib/i18n/translate";
import { pages } from "../../lib/navigation/entries";
import type { NotificationKind, SellerNotification } from "./port";

type Words = Pick<Translator, "t">;

export interface NotificationRow {
  key: string;
  kind: NotificationKind;
  href: string;
  title: string;
  text: string;
  code: string;
  when: string;
  isNew: boolean;
}

function textOf(one: SellerNotification, { t }: Words, format: TimeFormat): string {
  const { kind, recipientName: name, amount, pickupDeadline } = one;
  const place = one.place ?? t("party.place");
  switch (kind) {
    case "PAYMENT_CLAIMED":
      return amount
        ? t("notifications.PAYMENT_CLAIMED.amount", { name, amount: formatMoney(amount) })
        : t("notifications.PAYMENT_CLAIMED.text", { name });
    case "IN_LOCKER":
    case "AT_POINT":
      return pickupDeadline === null
        ? t("notifications.waiting.text", { place })
        : t("notifications.waiting.until", {
            place,
            when: t("reference.at", {
              date: format.date(pickupDeadline),
              time: format.time(pickupDeadline),
            }),
          });
    case "OUT_FOR_DELIVERY":
      return t("notifications.OUT_FOR_DELIVERY.text", { name });
    case "DELIVERED":
      return t("notifications.DELIVERED.text", { name });
    case "RETURNING":
      return t("notifications.RETURNING.text", { name });
  }
}

export function notificationRow(
  one: SellerNotification,
  now: number,
  words: Words,
  format: TimeFormat,
): NotificationRow {
  const time = format.time(one.at);
  return {
    key: one.id,
    kind: one.kind,
    href:
      one.kind === "PAYMENT_CLAIMED"
        ? pages.payOnDelivery.path
        : `/parcels/${encodeURIComponent(one.parcelId)}`,
    title: words.t(`notifications.${one.kind}.title`),
    text: textOf(one, words, format),
    code: formatTrackingNumber(one.trackingNumber),
    when: format.isSameDay(one.at, now)
      ? time
      : words.t("reference.at", { date: format.date(one.at), time }),
    isNew: !one.isRead,
  };
}

export function markTrouble(state: MutationState): WriteTrouble | null {
  if (state.kind !== "failed") return null;
  const { problem, isRefusal } = state.failure;
  if (!isRefusal) return { kind: "unknown" };
  if (problem.status === 403) return { kind: "noPermission" };
  if (problem.status === 429) return { kind: "tooMany", until: problem.retryAt };
  return { kind: "broken", reference: problem.reference };
}
