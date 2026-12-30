import { normalisePhone } from "@easylocker/rules";

import type { DetailItem } from "../../components/DetailList";
import type { WriteTrouble } from "../../components/WriteProblem";
import type { MutationState } from "../../lib/api/useMutation";
import { DEFAULT_COUNTRY } from "../../lib/format/defaults";
import { formatPhone } from "../../lib/format/phone";
import { formatMoney } from "../../lib/format/values";
import type { Translator } from "../../lib/i18n/translate";
import { type Moment, momentWords } from "../pay-on-delivery/model";
import {
  type FeePayment,
  type Method,
  type MethodKind,
  METHODS,
  type Offer,
  type PayLine,
} from "./port";

type Words = Pick<Translator, "t" | "plural">;

/** `checking` is for every status this page does not know: it promises nothing. */
export type Phase =
  "waiting" | "paid" | "failed" | "cancelled" | "expired" | "returned" | "checking";

const phases: Readonly<Record<string, Phase>> = {
  PENDING: "waiting",
  PAID: "paid",
  FAILED: "failed",
  CANCELLED: "cancelled",
  EXPIRED: "expired",
  REFUNDED: "returned",
  PARTIALLY_REFUNDED: "returned",
};

export const phaseOf = (status: string): Phase =>
  (Object.hasOwn(phases, status) ? phases[status] : undefined) ?? "checking";

export const isOpen = ({ status }: FeePayment): boolean =>
  ["waiting", "checking"].includes(phaseOf(status));

/** An answer that was overtaken on its way must not take back what is known already. */
export const newer = (known: FeePayment, answer: FeePayment): FeePayment =>
  answer.asOf < known.asOf || (isOpen(answer) && !isOpen(known)) ? known : answer;

const SECOND = 1_000;
/** People watch a prompt, so it is asked about often at first. A transfer can take a day. */
const PROMPT_WAITS = [3, 5, 5, 10, 10, 20, 30].map((seconds) => seconds * SECOND);
const TYPED_WAIT = 60 * SECOND;

export function waitBeforeLook({ way }: FeePayment, looks: number): number {
  if (way === "typed") return TYPED_WAIT;
  return PROMPT_WAITS[Math.min(looks, PROMPT_WAITS.length - 1)] ?? TYPED_WAIT;
}

export interface OfferedMethod {
  method: Method;
  /** Set when this much cannot be paid this way at once. */
  isTooMuch: boolean;
}

/** In our own order, and only what this page can draw. */
export function methodsIn({ methods, total }: Offer): OfferedMethod[] {
  return METHODS.flatMap((kind) => methods.filter((method) => method.kind === kind)).map(
    (method) => ({ method, isTooMuch: method.most !== null && total.minor > method.most.minor }),
  );
}

export function lineItems(lines: readonly PayLine[], { t, plural }: Words): DetailItem[] {
  return lines.map((line) => ({
    label: line.kind === "fees" ? plural("pay.line.fees", line.parcels) : t("pay.line.topUp"),
    value: formatMoney(line.amount),
  }));
}

export const isPhone = (text: string) => normalisePhone(text, DEFAULT_COUNTRY) !== null;

export interface ResultWords {
  title: string;
  /** What must not be missed. Empty when there is nothing of the kind. */
  strong: string;
  paragraphs: string[];
}

const nameOf = (method: MethodKind, { t }: Pick<Translator, "t">) => t(`pay.provider.${method}`);

export function resultWords(payment: FeePayment, words: Words): ResultWords {
  const { t } = words;
  const { method, way, received, amount } = payment;
  const phase = phaseOf(payment.status);
  const provider = nameOf(method, words);
  const phone = payment.payerPhone ? formatPhone(payment.payerPhone) : "";
  if (phase === "checking" && received) {
    return {
      title: t("pay.differs.title"),
      strong: t("pay.checking.strong"),
      paragraphs: [
        t("pay.differs.body", {
          received: formatMoney(received),
          amount: formatMoney(amount),
        }),
      ],
    };
  }
  const strong = phase === "checking" ? t("pay.checking.strong") : "";
  const title =
    phase === "waiting" ? t(`pay.waiting.${way}.title`) : t(`pay.${phase}.title`, { provider });
  switch (phase) {
    case "waiting":
      return {
        title,
        strong,
        paragraphs:
          way === "prompt"
            ? [t("pay.waiting.prompt.body", { phone, provider }), t("pay.noPin")]
            : [
                t(method === "bank" ? "pay.waiting.bank.body" : "pay.waiting.typed.body", {
                  provider,
                }),
                t("pay.waiting.leave"),
              ],
      };
    case "failed":
      return {
        title,
        strong,
        paragraphs: [
          t(`pay.failed.${payment.reason ?? "OTHER"}`, { provider }),
          t("pay.nothingMoved"),
        ],
      };
    case "cancelled":
    case "expired":
      return {
        title,
        strong,
        paragraphs: [t(`pay.${phase}.${way}.body`), t(`pay.again.${way}`)],
      };
    case "paid":
    case "returned":
    case "checking":
      return { title, strong, paragraphs: [t(`pay.${phase}.body`, { provider })] };
  }
}

const endLabels = {
  paid: "pay.fact.arrived",
  returned: "pay.fact.arrived",
  failed: "pay.fact.failed",
  cancelled: "pay.fact.cancelled",
  expired: "pay.fact.closed",
} as const;

export function resultFacts(payment: FeePayment, moment: Moment, words: Words): DetailItem[] {
  const { t } = words;
  const { payerPhone, account, payTo, reference, receipt, startedAt, endedAt, way } = payment;
  const phase = phaseOf(payment.status);
  const to = account ? `${account.bank}, ${account.number}` : payTo?.number;
  const when = (at: number) => momentWords(at, moment, words);
  return [
    { label: t("pay.fact.amount"), value: formatMoney(payment.amount) },
    ...(way === "prompt" && payerPhone
      ? [{ label: t("pay.fact.from"), value: formatPhone(payerPhone) }]
      : []),
    ...(way === "typed" && to ? [{ label: t("pay.fact.to"), value: to }] : []),
    { label: t("pay.fact.reference"), value: reference },
    ...(phase === "waiting" || phase === "checking" || endedAt === null
      ? [
          {
            label: t(way === "prompt" ? "pay.fact.promptSent" : "pay.fact.askedFor"),
            value: when(startedAt),
          },
          { label: t("pay.fact.checked"), value: when(payment.asOf) },
        ]
      : [{ label: t(endLabels[phase]), value: when(endedAt) }]),
    ...(receipt ? [{ label: t("pay.fact.receipt"), value: receipt }] : []),
  ];
}

/** `outOfDate` covers everything that has changed since the page was read. It is read again. */
export type StartTrouble = WriteTrouble | { kind: "badPhone" } | { kind: "outOfDate" };

export function startTrouble(state: MutationState): StartTrouble | null {
  if (state.kind !== "failed") return null;
  const { problem, isRefusal } = state.failure;
  if (!isRefusal) return { kind: "unknown" };
  if (problem.code === "invalid_phone") return { kind: "badPhone" };
  if (problem.status === 409) return { kind: "outOfDate" };
  if (problem.status === 403) return { kind: "noPermission" };
  if (problem.status === 429) return { kind: "tooMany", until: problem.retryAt };
  return { kind: "broken", reference: problem.reference };
}
