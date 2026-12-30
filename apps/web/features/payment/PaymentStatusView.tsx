"use client";

import { ReloadOutlined } from "@ant-design/icons";
import { Button } from "antd";

import { AsOf } from "../../components/AsOf";
import { CallSupport } from "../../components/CallSupport";
import { PageHeader } from "../../components/PageHeader";
import { StatusTag } from "../../components/StatusTag";
import { formatReference } from "../../lib/format/reference";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { formatMoney } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { statusEntry } from "../../lib/status/registry";
import styles from "./PaymentStatusView.module.css";
import type { usePaymentStatus } from "./usePaymentStatus";

export function PaymentStatusView(props: ReturnType<typeof usePaymentStatus>) {
  const { payment, check, checkAgain } = props;
  const { t } = useLanguage();
  const format = useTimeFormat();
  const entry = statusEntry("payment", payment.status);
  const isUnknown = entry.tone === "unknown";
  const reference = formatReference(payment.reference);
  const facts = [
    { term: t("payment.amount"), value: formatMoney(payment.amount) },
    { term: t("payment.for"), value: t("payment.forParcel", { name: payment.recipientName }) },
    { term: t("payment.promptSent"), value: format.time(payment.promptSentAt) },
    { term: t("payment.reference"), value: reference },
  ];
  const checkMessage = {
    idle: "",
    checking: "",
    checked: isUnknown ? t("payment.checked", { time: format.time(payment.asOf) }) : "",
    failed: t("payment.checkFailed"),
  }[check];

  return (
    <>
      <PageHeader title={t("payment.title")} />
      <div className={styles.columns}>
        <div className={styles.result}>
          <section className={`${styles.card} ${isUnknown ? styles.unknown : ""}`}>
            <div className={styles.top}>
              <StatusTag domain="payment" code={payment.status} />
              <AsOf at={payment.asOf} />
            </div>
            <h2 className={styles.title}>
              {isUnknown ? t("payment.unknown.title") : t(entry.label)}
            </h2>
            <p>{isUnknown ? t("payment.unknown.body") : t(entry.meaning)}</p>
            <dl className={styles.facts}>
              {facts.map(({ term, value }) => (
                <div key={term} className={styles.fact}>
                  <dt>{term}</dt>
                  <dd>{value}</dd>
                </div>
              ))}
            </dl>
          </section>
          {isUnknown ? (
            <>
              <Button
                type="primary"
                icon={<ReloadOutlined aria-hidden />}
                loading={check === "checking"}
                onClick={() => void checkAgain()}
              >
                {t("payment.check")}
              </Button>
              <p role="status">{checkMessage}</p>
            </>
          ) : null}
        </div>
        {isUnknown ? (
          <section className={`${styles.card} ${styles.aside}`}>
            <h2 className={styles.question}>{t("payment.moneyTaken.title")}</h2>
            <p>{t("payment.moneyTaken.body", { reference })}</p>
            <CallSupport />
          </section>
        ) : null}
      </div>
    </>
  );
}
