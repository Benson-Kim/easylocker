"use client";

import { CopyButton } from "../../components/CopyButton";
import { Section } from "../../components/Section";
import { formatMoney, type Money } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./FeePayment.module.css";
import type { BankAccount, MethodKind, MobileKind, PayTo } from "./port";

function Rows({ rows }: { rows: readonly { label: string; value: string; copied?: string }[] }) {
  const { t } = useLanguage();
  return (
    <ul className={styles.rows}>
      {rows.map(({ label, value, copied = value }) => (
        <li key={label} className={styles.row}>
          <p className={styles.rowWords}>
            <span className={styles.quiet}>{label}</span>
            <span className={styles.rowValue}>{value}</span>
          </p>
          <div role="group" aria-label={t("pay.copy", { what: label })}>
            <CopyButton text={copied} />
          </div>
        </li>
      ))}
    </ul>
  );
}

/** Whole shillings without the currency, because that is what the other app takes. */
const plainAmount = ({ minor }: Money) => String(minor / 100);

export function MobileToType({
  kind,
  payTo,
  amount,
}: {
  kind: MobileKind;
  payTo: PayTo;
  amount: Money;
}) {
  const { t } = useLanguage();
  return (
    <>
      <Section title={t("pay.type.title", { provider: t(`pay.provider.${kind}`) })}>
        <Rows
          rows={[
            { label: t(`pay.type.number.${kind}`), value: payTo.number },
            { label: t(`pay.type.reference.${kind}`), value: payTo.reference },
            {
              label: t("pay.fact.amount"),
              value: formatMoney(amount),
              copied: plainAmount(amount),
            },
          ]}
        />
      </Section>
      <Section title={t("pay.steps.title")}>
        <ol className={styles.steps}>
          <li>{t(`pay.steps.open.${kind}`)}</li>
          <li>{t(`pay.steps.numbers.${kind}`)}</li>
          <li>{t("pay.steps.amount")}</li>
        </ol>
      </Section>
    </>
  );
}

export function BankToType({ account, amount }: { account: BankAccount; amount: Money }) {
  const { t } = useLanguage();
  return (
    <Section title={t("pay.bank.title")}>
      <Rows
        rows={[
          { label: t("pay.bank.reference"), value: account.reference },
          { label: t("pay.bank.number"), value: account.number },
          { label: t("pay.bank.name"), value: account.name },
          { label: t("pay.bank.branch"), value: account.bank },
          { label: t("pay.fact.amount"), value: formatMoney(amount), copied: plainAmount(amount) },
        ]}
      />
    </Section>
  );
}

export const titleOf = (kind: MethodKind) => `pay.with.${kind}` as const;
