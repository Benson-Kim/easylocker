"use client";

import { WalletOutlined } from "@ant-design/icons";
import { Input } from "antd";

import { Field } from "../../components/Field";
import { Notice } from "../../components/Notice";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Booking.module.css";
import { allowsPayOnDelivery } from "./model";
import type { BookingWorkflow } from "./useBooking";

export function PaymentFields({ workflow }: { workflow: BookingWorkflow }) {
  const { form, problems, change } = workflow;
  const { t } = useLanguage();
  const isAllowed = allowsPayOnDelivery(form.kind);
  return (
    <div className={styles.fields}>
      <Field
        label={t("book.payOnDelivery")}
        hint={t(isAllowed ? "book.payOnDelivery.hint" : "book.payOnDelivery.locker")}
        problem={problems.payOnDelivery && t(problems.payOnDelivery)}
      >
        {(control) => (
          <Input
            {...control}
            inputMode="decimal"
            maxLength={16}
            disabled={!isAllowed}
            value={isAllowed ? form.payOnDelivery : ""}
            onChange={(event) => change({ payOnDelivery: event.target.value })}
          />
        )}
      </Field>
      {isAllowed ? (
        <Notice
          tone="neutral"
          Icon={WalletOutlined}
          title={t("book.payOnDelivery.direct")}
          body={t("parcel.payOnDelivery.direct")}
        />
      ) : null}
    </div>
  );
}
