"use client";

import { DetailList } from "../../components/DetailList";
import { Section } from "../../components/Section";
import { formatMoney } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Booking.module.css";
import { priceItems, priceState, totalItem } from "./review";
import type { BookingWorkflow } from "./useBooking";

/** What the parcel costs now, beside what it cost before when that moved. */
export function PriceSection({ workflow }: { workflow: BookingWorkflow }) {
  const { option, priceChange } = workflow;
  const { t } = useLanguage();
  const total = totalItem(workflow, { t });
  return (
    <Section title={t("parcel.price")}>
      {option ? (
        <>
          {priceChange ? (
            <DetailList
              amounts
              items={[{ label: t("book.price.before"), value: formatMoney(priceChange.before) }]}
            />
          ) : null}
          <DetailList amounts items={priceItems(option, priceChange !== null, { t })} />
          <p className={styles.quiet}>{t("book.quote")}</p>
        </>
      ) : (
        <>
          {total ? <DetailList amounts items={[total]} /> : null}
          <p role="status">{t(priceState(workflow))}</p>
        </>
      )}
    </Section>
  );
}
