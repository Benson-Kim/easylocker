"use client";

import { Button } from "antd";

import { DetailList } from "../../components/DetailList";
import { Section } from "../../components/Section";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Booking.module.css";
import { reviewParts } from "./review";
import type { BookingWorkflow } from "./useBooking";

export function ReviewFields({ workflow }: { workflow: BookingWorkflow }) {
  const { form, option, isSending, goTo } = workflow;
  const { t } = useLanguage();
  return reviewParts(form, option, { t }).map(({ section, items }) => (
    <Section
      key={section}
      title={t(`book.section.${section}`)}
      action={
        <Button
          type="link"
          className={styles.change ?? ""}
          disabled={isSending}
          aria-label={t(`book.change.${section}`)}
          onClick={() => goTo(section)}
        >
          {t("book.change")}
        </Button>
      }
    >
      <DetailList items={items} />
    </Section>
  ));
}
