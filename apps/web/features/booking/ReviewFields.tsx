"use client";

import { Button } from "antd";

import { DetailList } from "../../components/DetailList";
import { Section } from "../../components/Section";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Booking.module.css";
import { reviewParts } from "./review";
import type { BookingWorkflow } from "./useBooking";

export function ReviewFields({ workflow }: { workflow: BookingWorkflow }) {
  const { form, rules, option, steps, isSending, changeSection } = workflow;
  const { t } = useLanguage();
  return reviewParts(form, rules, option, { t }).map(({ section, items }) => (
    <Section
      key={section}
      title={t(`book.section.${section}`)}
      action={
        steps.includes(section) ? (
          <Button
            type="link"
            className={styles.change ?? ""}
            disabled={isSending}
            aria-label={t(`book.change.${section}`)}
            onClick={() => changeSection(section)}
          >
            {t("book.change")}
          </Button>
        ) : null
      }
    >
      <DetailList items={items} />
    </Section>
  ));
}
