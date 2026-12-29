import type { DetailItem } from "../../components/DetailList";
import type { MutationState } from "../../lib/api/useMutation";
import { moneyFromApi } from "../../lib/format/amount";
import { type HoursLine, openingHoursLines } from "../../lib/format/openingHours";
import { sizeWords, weightWords, priceLineLabel } from "../../lib/format/parcel";
import { placeLine } from "../../lib/format/place";
import { formatMoney, formatTrackingNumber, type TimeFormat } from "../../lib/format/values";
import type { MessageKey, Translator } from "../../lib/i18n/translate";
import { hasEnded } from "../../lib/status/parcelStates";
import type { AskedBack, ParcelDetails, Party } from "./port";

type Words = Pick<Translator, "t" | "plural" | "language">;

export function describeParty({ kind, organisation, person, place }: Party, { t }: Words): string {
  if (person) return person;
  switch (kind) {
    case "SELLER":
      return organisation ?? t("party.seller");
    case "RIDER":
      return organisation ? t("party.riderAt", { organisation }) : t("party.rider");
    case "LOCATION":
      return place ?? t("party.place");
    case "COMPARTMENT":
      return place ? t("parcels.destination.locker", { place }) : t("destination.locker");
    case "RECIPIENT":
      return t("party.recipient");
    case "OPERATOR":
      return organisation ? t("party.operatorAt", { organisation }) : t("party.operator");
  }
}

export interface TimelineEntry {
  key: string;
  title: string;
  /** Between whom. Null for the booking itself. */
  between: string | null;
  when: string;
  isUnconfirmed: boolean;
  isOnPaper: boolean;
  isCorrection: boolean;
}

function moment(at: number, { t }: Words, format: TimeFormat): string {
  return t("reference.at", { date: format.date(at), time: format.time(at) });
}

const movements: Readonly<Record<string, MessageKey>> = {
  COLLECT: "parcel.movement.COLLECT",
  TRANSFER: "parcel.movement.TRANSFER",
  DEPOSIT: "parcel.movement.DEPOSIT",
  HANDOVER: "parcel.movement.HANDOVER",
  PUT_BACK: "parcel.movement.PUT_BACK",
  RETURN: "parcel.movement.RETURN",
  RETURN_HANDOVER: "parcel.movement.RETURN_HANDOVER",
  TAKE_CUSTODY: "parcel.movement.TAKE_CUSTODY",
};

function movementLabel(movement: string): MessageKey {
  return (Object.hasOwn(movements, movement) && movements[movement]) || "parcel.movement.unknown";
}

/** Newest first, because where the parcel is now is the first thing anyone looks for. */
export function timelineOf(
  { handoffs, bookedAt }: Pick<ParcelDetails, "handoffs" | "bookedAt">,
  words: Words,
  format: TimeFormat,
): TimelineEntry[] {
  const booked: TimelineEntry = {
    key: "booked",
    title: words.t("parcel.timeline.booked"),
    between: null,
    when: moment(bookedAt, words, format),
    isUnconfirmed: false,
    isOnPaper: false,
    isCorrection: false,
  };
  const moves = handoffs.map((handoff, index) => ({
    key: `${index}-${handoff.occurredAt}`,
    title: words.t(movementLabel(handoff.movement)),
    between: words.t("parcel.handoff", {
      from: describeParty(handoff.from, words),
      to: describeParty(handoff.to, words),
    }),
    when: moment(handoff.occurredAt, words, format),
    isUnconfirmed: handoff.isUnconfirmed,
    isOnPaper: handoff.isOnPaper,
    isCorrection: handoff.isCorrection,
  }));
  return [booked, ...moves].reverse();
}

const destinationLabels = {
  DOOR: "destination.door",
  POINT: "destination.point",
  LOCKER: "destination.locker",
} as const satisfies Record<ParcelDetails["destination"]["kind"], MessageKey>;

function recipientItems(parcel: ParcelDetails, { t }: Words): DetailItem[] {
  const { recipient, destination } = parcel;
  const { address, place, name } = destination;
  // The API names an address after its landmark or its text, so the name would be said twice.
  const parts = address ? [address.text, address.landmark] : [name, place?.area];
  const where = placeLine(...parts);
  return [
    ...(recipient.email ? [{ label: t("parcel.recipient.email"), value: recipient.email }] : []),
    { label: t(destinationLabels[destination.kind]), value: where || "–" },
  ];
}

function contentItems(parcel: ParcelDetails, { t }: Words): DetailItem[] {
  return [
    { label: t("parcel.contents"), value: parcel.contents },
    { label: t("parcel.size"), value: sizeWords(parcel.size, { t }) },
    { label: t("parcel.weight"), value: weightWords(parcel.size.weightG, { t }) },
    ...(parcel.declaredValue
      ? [{ label: t("parcel.declaredValue"), value: formatMoney(parcel.declaredValue) }]
      : []),
    { label: t("parcel.service"), value: t(`service.${parcel.service}`) },
    {
      label: t("parcel.handOver"),
      value: t(parcel.isDroppedOff ? "book.handOver.self" : "book.handOver.rider"),
    },
    ...(parcel.collectedFrom && !parcel.isDroppedOff
      ? [{ label: t("parcel.fromArea"), value: parcel.collectedFrom }]
      : []),
  ];
}

function priceItems({ price }: ParcelDetails, { t }: Words): DetailItem[] {
  return [
    ...price.lines.map(({ kind, amount }) => ({
      label: t(priceLineLabel(kind)),
      value: formatMoney(amount),
    })),
    { label: t("price.total"), value: formatMoney(price.total), isTotal: true },
  ];
}

export interface ParcelScreen {
  code: string;
  status: string;
  recipientName: string;
  /** Shown only once somebody asks for it. */
  recipientPhone: string;
  recipient: DetailItem[];
  hours: HoursLine[];
  placeStatus: string | null;
  contents: DetailItem[];
  price: DetailItem[];
  payOnDelivery: string | null;
  payOnDeliveryStatus: string | null;
  /** The buyer says they paid and nobody has checked. */
  claim: { name: string; amount: string } | null;
  canAnswerPayment: boolean;
  /** Since when the time to collect stands still. The deadline then says nothing. */
  pausedSince: string | null;
  timeline: TimelineEntry[];
  hasEarlierHandoffs: boolean;
  hasUnconfirmed: boolean;
  deadline: string | null;
  failedAttempts: string | null;
  cancelled: { reason: string; note: string | null } | null;
  canCancel: boolean;
  canRequestReturn: boolean;
  askedBack: AskedBack | null;
  /** The seller has it back by the word of our staff, and by no device. */
  isBackByOurWord: boolean;
  needsContentsCheck: boolean;
  /** The point or locker, while the seller still has the parcel and a place can run out. */
  placeToKeep: string | null;
  /** A label is of no use once somebody has taken the parcel. */
  canPrintLabel: boolean;
}

const UNSETTLED = new Set(["EXPECTED", "CLAIMED_PAID", "DISPUTED"]);

function claimOn({ status, payOnDelivery, payOnDeliveryStatus, recipient }: ParcelDetails) {
  return payOnDeliveryStatus === "CLAIMED_PAID" && payOnDelivery && !hasEnded(status)
    ? { name: recipient.name, amount: formatMoney(payOnDelivery) }
    : null;
}

const backByOurWord = ({ handoffs }: ParcelDetails) => {
  const last = handoffs.at(-1);
  return last !== undefined && last.isCorrection && last.to.kind === "SELLER";
};

const NOT_WAITING = new Set(["EXPIRED", "RETURNING"]);
/** Its recipient can collect it no more, so the last day says nothing. */
const goesBack = ({ status }: ParcelDetails) => NOT_WAITING.has(status) || hasEnded(status);

const WITH_SELLER = new Set(["BOOKED", "READY"]);
const isStillWithSeller = ({ status }: ParcelDetails) => WITH_SELLER.has(status);

export function parcelScreen(
  parcel: ParcelDetails,
  words: Words,
  format: TimeFormat,
): ParcelScreen {
  const { place } = parcel.destination;
  return {
    code: formatTrackingNumber(parcel.trackingNumber),
    status: parcel.status,
    recipientName: parcel.recipient.name,
    recipientPhone: parcel.recipient.phone,
    recipient: recipientItems(parcel, words),
    hours: place ? openingHoursLines(place.hours, words.language) : [],
    placeStatus:
      place && place.status.toUpperCase() !== "ACTIVE" ? place.status.toUpperCase() : null,
    contents: contentItems(parcel, words),
    price: priceItems(parcel, words),
    payOnDelivery: parcel.payOnDelivery ? formatMoney(parcel.payOnDelivery) : null,
    payOnDeliveryStatus: parcel.payOnDeliveryStatus,
    claim: claimOn(parcel),
    canAnswerPayment: UNSETTLED.has(parcel.payOnDeliveryStatus ?? "") && !hasEnded(parcel.status),
    pausedSince:
      parcel.deadlinePausedSince === null
        ? null
        : moment(parcel.deadlinePausedSince, words, format),
    timeline: timelineOf(parcel, words, format),
    hasEarlierHandoffs: parcel.hasEarlierHandoffs,
    hasUnconfirmed: parcel.handoffs.some(({ isUnconfirmed }) => isUnconfirmed),
    deadline:
      parcel.pickupDeadline && !goesBack(parcel)
        ? moment(parcel.pickupDeadline, words, format)
        : null,
    failedAttempts:
      parcel.failedAttempts > 0
        ? words.plural("parcel.failedAttempts", parcel.failedAttempts)
        : null,
    cancelled: parcel.cancellation && {
      reason: words.t(`cancel.reason.${parcel.cancellation.reason}`),
      note: parcel.cancellation.note,
    },
    canCancel: parcel.canCancel,
    canRequestReturn: parcel.canRequestReturn,
    askedBack: hasEnded(parcel.status) ? null : parcel.askedBack,
    isBackByOurWord: backByOurWord(parcel),
    needsContentsCheck: parcel.needsContentsCheck && isStillWithSeller(parcel),
    placeToKeep: place && isStillWithSeller(parcel) ? parcel.destination.name : null,
    canPrintLabel: isStillWithSeller(parcel),
  };
}

export type ActionProblem =
  | { kind: "changed" }
  | { kind: "tooLate" }
  | { kind: "placeFull" }
  | { kind: "placeClosed" }
  | { kind: "alreadySaid" }
  /** The recipient has paid the seller, who has to promise it back. Null when no sum was said. */
  | { kind: "payBack"; amount: string | null }
  | { kind: "unknown" }
  | { kind: "broken"; reference: string | null };

const TOO_LATE = new Set([
  "not_possible_in_this_state",
  "return_not_possible",
  "return_already_planned",
]);

function owedIn({ owed }: Readonly<Record<string, unknown>>): string | null {
  if (typeof owed !== "object" || owed === null) return null;
  const { amount, currency } = owed as Record<string, unknown>;
  return typeof amount === "string" && typeof currency === "string"
    ? formatMoney(moneyFromApi(amount, currency))
    : null;
}

export function actionProblem(state: MutationState): ActionProblem | null {
  if (state.kind !== "failed") return null;
  const { problem, isRefusal } = state.failure;
  if (!isRefusal) return { kind: "unknown" };
  if (problem.code === "stale_version" || problem.code === "nobody_said_so")
    return { kind: "changed" };
  if (problem.code === "already_said") return { kind: "alreadySaid" };
  if (problem.code === "pay_back_first")
    return { kind: "payBack", amount: owedIn(problem.details) };
  if (problem.code === "no_capacity") return { kind: "placeFull" };
  if (problem.code === "location_unavailable") return { kind: "placeClosed" };
  return TOO_LATE.has(problem.code)
    ? { kind: "tooLate" }
    : { kind: "broken", reference: problem.reference };
}

/** After these the copy on screen is out of date. */
export function needsReload(problem: ActionProblem | null): boolean {
  return problem?.kind === "changed" || problem?.kind === "tooLate";
}
