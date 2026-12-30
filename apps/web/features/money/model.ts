import { typedAmount } from "../../lib/format/amount";
import { formatPhone } from "../../lib/format/phone";
import {
  formatMoney,
  formatMonth,
  formatTrackingNumber,
  type Money,
} from "../../lib/format/values";
import type { Translator } from "../../lib/i18n/translate";
import { phaseOf } from "../fee-payment/model";
import { type Moment, momentWords } from "../pay-on-delivery/model";
import type { BalanceEntry, Refund, Statement, TopUpRules } from "./port";

type Words = Pick<Translator, "t" | "language">;

export const without = ({ minor, currency }: Money): Money => ({
  minor: Math.abs(minor),
  currency,
});

export interface EntryRow {
  key: string;
  title: string;
  when: string;
  how: string;
  amount: string;
  status: string | null;
  /** What to do, or not to do, while it is not settled. Empty when it is. */
  note: string;
  isUnsettled: boolean;
}

export function entryRow(entry: BalanceEntry, moment: Moment, words: Words): EntryRow {
  const { t } = words;
  const { id, kind, at, amount, direction, method, parcel, status } = entry;
  const phase = phaseOf(status);
  const counts = phase === "paid";
  const sign = direction === "in" ? "+" : "−";
  const isUnsettled = phase === "waiting" || phase === "checking";
  return {
    key: id,
    title: parcel
      ? t(`money.entry.${kind}.parcel`, { number: formatTrackingNumber(parcel.trackingNumber) })
      : t(`money.entry.${kind}`),
    when: momentWords(at, moment, words),
    how: method ? t(`pay.method.${method}`) : t("money.entry.balance"),
    // A sign says that it moved the balance, so what has not moved it carries none.
    amount: counts ? `${sign} ${formatMoney(amount)}` : formatMoney(amount),
    status: kind === "FEE" && counts ? null : status,
    note: isUnsettled ? t(`money.entry.${phase}`) : counts ? "" : t("money.entry.notCounted"),
    isUnsettled,
  };
}

export type TopUpProblem = "empty" | "whole" | "tooLittle" | "tooMuch";

/** Whole shillings, because that is what every way to pay takes. */
export function topUpAmount(
  text: string,
  { least, most }: TopUpRules,
): { amount: Money } | { problem: TopUpProblem } {
  if (text.trim() === "") return { problem: "empty" };
  const typed = typedAmount(text);
  if (typed === null || !/^\d+(?:\.0{1,2})?$/.test(typed)) return { problem: "whole" };
  const minor = Number.parseInt(typed, 10) * 100;
  if (minor < least.minor) return { problem: "tooLittle" };
  if (minor > most.minor) return { problem: "tooMuch" };
  return { amount: { minor, currency: least.currency } };
}

export type StatementState = "open" | "closing" | "closed";

export interface StatementRow {
  key: string;
  title: string;
  state: StatementState;
  /** What is still missing. Empty once the month is closed. */
  note: string;
  parcels: string;
  fees: string;
  topUps: string;
  refunds: string;
  invoice: string;
  canDownloadInvoice: boolean;
}

/**
 * A month is over by the server's clock where the seller is, not by this device's. Until the
 * server has closed it the numbers can still move.
 */
export function statementState(
  { month, isClosed }: Pick<Statement, "month" | "isClosed">,
  asOf: number,
  format: Moment["format"],
): StatementState {
  if (isClosed) return "closed";
  return month < format.monthOf(asOf) ? "closing" : "open";
}

function invoiceWords({ invoice, fees, isClosed }: Statement, { t }: Words): string {
  if (!invoice) {
    return t(isClosed && fees.minor === 0 ? "money.invoice.notNeeded" : "money.invoice.none");
  }
  const { number, status, replacedBy } = invoice;
  if (status === "VOID") {
    return replacedBy
      ? t("money.invoice.replaced", { number, by: replacedBy })
      : t("money.invoice.void", { number });
  }
  return number;
}

export function statementRow(
  statement: Statement,
  asOf: number,
  format: Moment["format"],
  words: Words,
): StatementRow {
  const { id, month, parcels, fees, topUps, refunds, invoice } = statement;
  const state = statementState(statement, asOf, format);
  return {
    key: id,
    title: formatMonth(month, words.language),
    state,
    note: state === "closed" ? "" : words.t(`money.statement.${state}`),
    parcels: String(parcels),
    fees: formatMoney(fees),
    topUps: formatMoney(topUps),
    refunds: formatMoney(refunds),
    invoice: invoiceWords(statement, words),
    canDownloadInvoice:
      invoice !== null && (invoice.status !== "VOID" || invoice.replacedBy !== null),
  };
}

export interface RefundRow {
  key: string;
  title: string;
  when: string;
  amount: string;
  status: string;
  note: string;
}

export function refundRow(refund: Refund, moment: Moment, words: Words): RefundRow {
  const { t } = words;
  const { id, at, reason, trackingNumber, amount, status, phone } = refund;
  const phase = phaseOf(status);
  const where = phone
    ? t("money.refund.phone", { phone: formatPhone(phone) })
    : t("money.refund.balance");
  return {
    key: id,
    title: [t(`money.refund.${reason}`), trackingNumber ? formatTrackingNumber(trackingNumber) : ""]
      .filter(Boolean)
      .join(", "),
    when: moment.format.date(at),
    amount: formatMoney(amount),
    // The payment back is what is paid. To the seller that reads as money returned.
    status: phase === "paid" ? "REFUNDED" : status,
    note:
      phase === "paid"
        ? t("money.refund.done", { where })
        : phase === "waiting"
          ? t("money.refund.sending", { where })
          : phase === "checking"
            ? t("money.refund.checking")
            : t("money.refund.failed"),
  };
}
