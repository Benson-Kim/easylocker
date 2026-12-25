"use client";

import { WalletOutlined } from "@ant-design/icons";
import { Input } from "antd";

import { Field } from "../../components/Field";
import { Notice } from "../../components/Notice";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { RemovedAmount } from "./RemovedAmount";
import styles from "./Booking.module.css";
import { whyNoPayment } from "./model";
import type { BookingWorkflow } from "./useBooking";

export function PaymentFields({ workflow }: { workflow: BookingWorkflow }) {
  const { form, problems, rules, change } = workflow;
  const { t } = useLanguage();
  const whyNot = whyNoPayment(form, rules);
  if (whyNot) {
    return (
      <div className={styles.fields}>
        <p>{t(`book.payOnDelivery.${whyNot}`)}</p>
        <RemovedAmount form={form} rules={rules} />
      </div>
    );
  }
  return (
    <div className={styles.fields}>
      <Field
        label={t("book.payOnDelivery")}
        hint={t("book.payOnDelivery.hint")}
        problem={problems.payOnDelivery && t(problems.payOnDelivery)}
      >
        {(control) => (
          <Input
            {...control}
            inputMode="decimal"
            maxLength={16}
            value={form.payOnDelivery}
            onChange={(event) => change({ payOnDelivery: event.target.value })}
          />
        )}
      </Field>
      <Notice
        tone="neutral"
        Icon={WalletOutlined}
        title={t("book.payOnDelivery.direct")}
        body={t("parcel.payOnDelivery.direct")}
      />
    </div>
  );
}
