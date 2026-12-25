"use client";

import { WalletOutlined } from "@ant-design/icons";

import { Notice } from "../../components/Notice";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { BookingForm } from "./model";
import { removedAmount } from "./review";

/** Said before it happens, so an amount someone typed is never dropped in silence. */
export function RemovedAmount({ form }: { form: BookingForm }) {
  const { t } = useLanguage();
  const amount = removedAmount(form);
  return amount === null ? null : (
    <Notice
      tone="attention"
      Icon={WalletOutlined}
      title={t("book.removed.title", { amount })}
      body={t("book.removed.body")}
    />
  );
}
