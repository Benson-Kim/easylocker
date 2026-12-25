"use client";

import { WalletOutlined } from "@ant-design/icons";
import { Input } from "antd";

import { ButtonLink } from "../../components/ButtonLink";
import { Field } from "../../components/Field";
import { Notice } from "../../components/Notice";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { RemovedAmount } from "./RemovedAmount";
import styles from "./Booking.module.css";
import { whyNoPayment } from "./model";
import type { BookingWorkflow } from "./useBooking";

interface NoTillProps {
  workflow: BookingWorkflow;
  /** Null for whoever may not set the till. */
  tillHref: string | null;
}

/** What is typed so far stays on this device, so going there and back loses nothing. */
function NoTill({ workflow, tillHref }: NoTillProps) {
  const { form, rules, keeping, isStored } = workflow;
  const { t } = useLanguage();
  const isKept = isStored || keeping === "kept";
  const more = tillHref ? (isKept ? "till.first.kept" : null) : "till.first.administrator";
  return (
    <div className={styles.fields}>
      <Notice
        tone="neutral"
        Icon={WalletOutlined}
        title={t("till.first.title")}
        body={[t("till.first.body"), more ? t(more) : ""].filter(Boolean).join(" ")}
        action={
          tillHref ? <ButtonLink href={tillHref}>{t("home.task.till.open")}</ButtonLink> : undefined
        }
      />
      <RemovedAmount form={form} rules={rules} />
    </div>
  );
}

export function PaymentFields({ workflow, tillHref }: NoTillProps) {
  const { form, problems, rules, change } = workflow;
  const { t } = useLanguage();
  const whyNot = whyNoPayment(form, rules);
  if (whyNot === "noTill") return <NoTill workflow={workflow} tillHref={tillHref} />;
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
