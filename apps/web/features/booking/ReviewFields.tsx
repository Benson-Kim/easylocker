"use client";

import { Button } from "antd";

import { DetailList } from "../../components/DetailList";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Booking.module.css";
import { priceItems, reviewParts } from "./review";
import type { BookingWorkflow } from "./useBooking";

export function ReviewFields({ workflow }: { workflow: BookingWorkflow }) {
  const { form, option, priceChange, online, quote, goTo } = workflow;
  const { t } = useLanguage();
  return (
    <div className={styles.fields}>
      {reviewParts(form, option, { t }).map(({ section, items }) => (
        <div key={section} className={styles.fields}>
          <DetailList items={items} />
          <div>
            <Button onClick={() => goTo(section)}>{t(`book.change.${section}`)}</Button>
          </div>
        </div>
      ))}
      {option ? (
        <DetailList amounts items={priceItems(option, priceChange !== null, { t })} />
      ) : (
        <p role="status">
          {t(
            !online
              ? "book.review.noPriceOffline"
              : quote.state.kind === "loading"
                ? "book.service.loading"
                : "book.review.noPrice",
          )}
        </p>
      )}
    </div>
  );
}
