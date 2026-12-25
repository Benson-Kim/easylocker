"use client";

import { WalletOutlined } from "@ant-design/icons";

import { Notice } from "../../components/Notice";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { type BookingForm, type BookingRules, whyNoPayment } from "./model";
import { removedAmount } from "./review";

/** Said before it happens, so an amount someone typed is never dropped in silence. */
export function RemovedAmount({ form, rules }: { form: BookingForm; rules: BookingRules }) {
  const { t } = useLanguage();
  const amount = removedAmount(form, rules);
  return amount === null ? null : (
    <Notice
      tone="attention"
      Icon={WalletOutlined}
      title={t("book.removed.title", { amount })}
      body={t(`book.removed.${whyNoPayment(form, rules) ?? "locker"}.body`)}
    />
  );
}
