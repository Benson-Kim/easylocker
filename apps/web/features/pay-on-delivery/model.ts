import type { ProblemCode } from "../../lib/api/problem";
import type { WriteTrouble } from "../../components/WriteProblem";
import type { MutationState } from "../../lib/api/useMutation";
import { formatMoney, formatTrackingNumber, type TimeFormat } from "../../lib/format/values";
import type { Translator } from "../../lib/i18n/translate";
import type { AnswerKind, DuePayment, GivenAnswer, PayeeTill, PaymentStatus } from "./port";

type Words = Pick<Translator, "t">;
export interface Moment {
  now: number;
  format: TimeFormat;
}

export const GROUPS = ["claimed", "expected", "answered"] as const;
export type Group = (typeof GROUPS)[number];

const groupOf: Record<PaymentStatus, Group> = {
  CLAIMED_PAID: "claimed",
  EXPECTED: "expected",
  CONFIRMED: "answered",
  DISPUTED: "answered",
  WAIVED: "answered",
};

/** What the seller can still say, from the states of a payment on delivery. */
const answersTo: Record<PaymentStatus, readonly AnswerKind[]> = {
  CLAIMED_PAID: ["confirm", "dispute", "waive"],
  EXPECTED: ["confirm", "waive"],
  CONFIRMED: [],
  DISPUTED: ["waive"],
  WAIVED: [],
};

export interface PaymentRow {
  key: string;
  href: string;
  recipient: string;
  amount: string;
  code: string;
  status: PaymentStatus;
  /** Who said what, and when. */
  when: string;
  /** Why it was let go. Empty for anything else. */
  why: string;
  /** Said while the time to collect stands still. Empty while it runs. */
  paused: string;
  answers: readonly AnswerKind[];
  payment: DuePayment;
}

const DAY = 24 * 60 * 60_000;

/** Today and yesterday by name, because an answer is about the last few minutes or hours. */
export function momentWords(at: number, { now, format }: Moment, { t }: Words): string {
  const time = format.time(at);
  if (format.isSameDay(at, now)) return t("payOnDelivery.today", { time });
  if (format.isSameDay(at, now - DAY)) return t("payOnDelivery.yesterday", { time });
  return t("reference.at", { date: format.date(at), time });
}

type AnsweredStatus = "CONFIRMED" | "DISPUTED" | "WAIVED";
const isAnswered = (status: PaymentStatus): status is AnsweredStatus =>
  groupOf[status] === "answered";

export function answerWords(
  status: PaymentStatus,
  answer: GivenAnswer | null,
  moment: Moment,
  { t }: Words,
): string {
  if (!isAnswered(status) || !answer) return "";
  const when = momentWords(answer.at, moment, { t });
  return t(`payOnDelivery.${status}.${answer.by ?? "nobody"}`, { when });
}

function whenWords(payment: DuePayment, moment: Moment, { t }: Words): string {
  const { status, claimedAt, bookedAt, answer } = payment;
  if (status === "EXPECTED") {
    return t("payOnDelivery.EXPECTED.when", { date: moment.format.date(bookedAt) });
  }
  if (status !== "CLAIMED_PAID") return answerWords(status, answer, moment, { t });
  return claimedAt === null
    ? ""
    : t("payOnDelivery.CLAIMED_PAID.when", { when: momentWords(claimedAt, moment, { t }) });
}

function whyWords({ answer }: DuePayment, { t }: Words): string {
  if (!answer?.reason) return "";
  return [t(`payOnDelivery.reason.${answer.reason}`), answer.note].filter(Boolean).join(": ");
}

export function paymentRow(payment: DuePayment, moment: Moment, words: Words): PaymentRow {
  const { parcelId, status, pausedSince } = payment;
  return {
    key: parcelId,
    href: `/parcels/${encodeURIComponent(parcelId)}`,
    recipient: payment.recipientName,
    amount: formatMoney(payment.amount),
    code: formatTrackingNumber(payment.trackingNumber),
    status,
    when: whenWords(payment, moment, words),
    why: whyWords(payment, words),
    paused:
      pausedSince === null
        ? ""
        : words.t("payOnDelivery.paused", { when: momentWords(pausedSince, moment, words) }),
    answers: answersTo[status],
    payment,
  };
}

export interface PaymentSection {
  group: Group;
  title: string;
  rows: readonly PaymentRow[];
}

/** `isWhole` is true when every payment is on this page. Only then can anyone count them. */
export function paymentSections(
  rows: readonly PaymentRow[],
  isWhole: boolean,
  { t }: Words,
): PaymentSection[] {
  return GROUPS.map((group) => {
    const own = rows.filter(({ status }) => groupOf[status] === group);
    const title = t(`payOnDelivery.group.${group}`);
    return {
      group,
      title: isWhole ? t("payOnDelivery.group.counted", { title, count: own.length }) : title,
      rows: own,
    };
  }).filter(({ rows: own }) => own.length > 0);
}

export function tillWords(till: PayeeTill | null, { t }: Words): string {
  if (!till) return t("payOnDelivery.till.yours");
  return "number" in till
    ? t("payOnDelivery.till.number", { number: till.number })
    : t("payOnDelivery.till.endsIn", { digits: till.endsIn });
}

/** `changed` closes the question, because it was asked about a copy that is out of date. */
export type AnswerTrouble = WriteTrouble | { kind: "noteNeeded" };

const CHANGED = new Set<ProblemCode>(["stale_version", "not_possible_in_this_state"]);

export function answerTrouble(state: MutationState): AnswerTrouble | null {
  if (state.kind !== "failed") return null;
  const { problem, isRefusal } = state.failure;
  if (!isRefusal) return { kind: "unknown" };
  if (CHANGED.has(problem.code)) return { kind: "changed" };
  if (problem.code === "reason_required") return { kind: "noteNeeded" };
  if (problem.status === 403) return { kind: "noPermission" };
  if (problem.status === 404) return { kind: "gone" };
  if (problem.status === 429) return { kind: "tooMany", until: problem.retryAt };
  return { kind: "broken", reference: problem.reference };
}

/** What to say when the payment had moved on before the answer arrived. */
export function changedWords(
  before: DuePayment,
  now: DuePayment | null,
  moment: Moment,
  words: Words,
) {
  const { t } = words;
  const name = before.recipientName;
  const amount = formatMoney(before.amount);
  if (now && isAnswered(now.status)) {
    const answer = answerWords(now.status, now.answer, moment, words);
    return {
      title: t("payOnDelivery.already.title"),
      body: t("payOnDelivery.already.body", { name, amount, answer }),
    };
  }
  return {
    title: t("payOnDelivery.changed.title"),
    body:
      now?.status === "CLAIMED_PAID"
        ? t("payOnDelivery.changed.claimed", { name, amount })
        : t("payOnDelivery.changed.body", { name, amount }),
  };
}
