import type { DetailItem } from "../../components/DetailList";
import { moneyFromApi, typedAmount } from "../../lib/format/amount";
import {
  formatSides,
  formatWeight,
  priceLineLabel,
  sizeWords,
  weightWords,
} from "../../lib/format/parcel";
import { formatPhone } from "../../lib/format/phone";
import { formatMoney } from "../../lib/format/values";
import type { MessageKey, Translator } from "../../lib/i18n/translate";
import {
  type BookingForm,
  type BookingRules,
  dropOffOf,
  hasTypedSize,
  hasTypedWeight,
  payOnDeliveryOf,
  removedPayOnDelivery,
  type Section,
  sizeOf,
  whyNoPayment,
} from "./model";
import type { DestinationKind, QuoteOption } from "./port";
import { namesOfGoods } from "./refusedGoods";
import type { QuoteState } from "./useQuote";

type Words = Pick<Translator, "t">;
const CURRENCY = "KES";

const destinations: Record<DestinationKind, MessageKey> = {
  DOOR: "destination.door",
  POINT: "destination.point",
  LOCKER: "destination.locker",
};

const joined = (...parts: (string | null | undefined)[]) =>
  parts
    .map((part) => part?.trim())
    .filter(Boolean)
    .join(", ");

/** The amount that cannot be collected, as it will be shown. Null when there is none. */
export function removedAmount(
  form: BookingForm,
  rules: BookingRules,
  currency = CURRENCY,
): string | null {
  const removed = removedPayOnDelivery(form, rules);
  return removed === null ? null : formatMoney(moneyFromApi(removed, currency));
}

/** Where it goes, in one line. */
export function destinationWords(form: BookingForm, { t }: Words): string {
  const where =
    form.kind === "DOOR"
      ? joined(form.toArea, form.address)
      : joined(form.place?.name, form.place?.area);
  return joined(t(destinations[form.kind]), where);
}

export interface PriceFacts {
  online: boolean;
  quote: { state: { kind: string } };
}

/** Why there is no price to show. */
export function priceState({ online, quote }: PriceFacts): MessageKey {
  if (!online) return "book.review.noPriceOffline";
  switch (quote.state.kind) {
    case "loading":
      return "book.service.loading";
    case "needsDetails":
      return "book.service.needsDetails";
    default:
      return "book.review.noPrice";
  }
}

export interface ReviewPart {
  section: Section;
  items: DetailItem[];
}

/** Everything that will be sent, in the order it was asked for. */
export function reviewParts(
  form: BookingForm,
  rules: BookingRules,
  option: QuoteOption | null,
  { t }: Words,
) {
  const whyNot = whyNoPayment(form, rules);
  const size = sizeOf(form);
  const dropOff = dropOffOf(form);
  const removed = removedAmount(form, rules, option?.total.currency);
  const payOnDelivery = moneyFromApi(
    payOnDeliveryOf(form, rules),
    option?.total.currency ?? CURRENCY,
  );
  const declared = typedAmount(form.declaredValue);
  const where =
    form.kind === "DOOR"
      ? joined(form.toArea, form.address, form.landmark)
      : joined(form.place?.name, form.place?.area);
  const parts: ReviewPart[] = [
    {
      section: "recipient",
      items: [
        { label: t("parcel.recipient.name"), value: form.name.trim() },
        { label: t("parcel.recipient.phone"), value: formatPhone(form.phone) },
        ...(form.email.trim()
          ? [{ label: t("parcel.recipient.email"), value: form.email.trim() }]
          : []),
      ],
    },
    {
      section: "parcel",
      items: [
        { label: t("parcel.contents"), value: form.contents.trim() },
        ...(form.isDiscreet
          ? [{ label: t("parcel.discreet"), value: t("parcel.discreet.yes") }]
          : []),
        ...(size
          ? [
              {
                label: t("parcel.size"),
                value: hasTypedSize(form) ? formatSides(size) : sizeWords(size, { t }),
              },
              {
                label: t("parcel.weight"),
                value: hasTypedWeight(form)
                  ? formatWeight(size.weightG)
                  : weightWords(size.weightG, { t }),
              },
            ]
          : []),
        ...(declared
          ? [
              {
                label: t("parcel.declaredValue"),
                value: formatMoney(moneyFromApi(declared, option?.total.currency ?? CURRENCY)),
              },
            ]
          : []),
        ...(form.refusedGoods
          ? [
              {
                label: t("book.refusedGoods.label"),
                value: namesOfGoods(form.refusedGoods.contains, t) || t("book.refusedGoods.none"),
              },
            ]
          : []),
      ],
    },
    {
      section: "destination",
      items: [
        {
          label: t("parcel.handOver"),
          value: form.isDroppedOff
            ? dropOff
              ? t("book.handOver.at", { place: joined(dropOff.name, dropOff.area) })
              : t("book.review.noPlace")
            : t("book.handOver.rider"),
        },
        { label: t("parcel.fromArea"), value: form.fromArea.trim() },
        { label: t(destinations[form.kind]), value: where || t("book.review.noPlace") },
      ],
    },
    {
      section: "service",
      items: [
        {
          label: t("parcel.service"),
          value: form.service ? t(`service.${form.service}`) : t("book.review.noService"),
        },
      ],
    },
    {
      section: "payment",
      items: [
        {
          label: t("book.review.amount"),
          value: removed
            ? t(`book.removed.${whyNot ?? "locker"}.review`, { amount: removed })
            : whyNot
              ? t(`book.review.noPay.${whyNot}`)
              : payOnDelivery.minor > 0
                ? formatMoney(payOnDelivery)
                : t("book.review.nothingDue"),
        },
      ],
    },
  ];
  return parts;
}

export interface TotalFacts {
  option: QuoteOption | null;
  quote: { state: QuoteState };
}

/** The price in one line, as early as there is one. Null while the form says too little. */
export function totalItem({ option, quote }: TotalFacts, { t }: Words): DetailItem | null {
  if (option) return { label: t("price.total"), value: formatMoney(option.total) };
  const { state } = quote;
  if (state.kind === "loading")
    return { label: t("price.total"), value: t("book.service.loading") };
  if (state.kind !== "ready") return null;
  const [cheapest] = [...state.quote.options].sort((a, b) => a.total.minor - b.total.minor);
  return cheapest
    ? {
        label: t("price.total"),
        value: t("book.bar.from", { total: formatMoney(cheapest.total) }),
      }
    : null;
}

/** The lines add up to the total only while the price is the one they came with. */
export function priceItems(option: QuoteOption, hasChanged: boolean, { t }: Words): DetailItem[] {
  return [
    ...(hasChanged
      ? []
      : option.lines.map(({ kind, amount }) => ({
          label: t(priceLineLabel(kind)),
          value: formatMoney(amount),
        }))),
    { label: t("price.total"), value: formatMoney(option.total), isTotal: true },
  ];
}
