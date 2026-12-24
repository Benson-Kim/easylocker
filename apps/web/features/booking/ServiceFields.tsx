"use client";

import { Button, Input, Radio } from "antd";
import { useId } from "react";

import { Field } from "../../components/Field";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { formatMoney } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Booking.module.css";
import { allowsPayOnDelivery } from "./model";
import type { Quote, ServiceCode } from "./port";
import type { BookingWorkflow } from "./useBooking";

function Options({ workflow, quote }: { workflow: BookingWorkflow; quote: Quote }) {
  const { form, problems, change } = workflow;
  const { t } = useLanguage();
  const format = useTimeFormat();
  const labelId = useId();
  const problemId = useId();
  const { options, missing } = quote;
  const to = form.kind === "DOOR" ? form.toArea.trim() : (form.place?.area ?? "");
  const soonest = options.length > 0 ? Math.min(...options.map((one) => one.expiresAt)) : null;
  return (
    <>
      <p id={labelId} className={styles.strong}>
        {t(options.length > 0 ? "book.service.choose" : "book.service.none")}
      </p>
      {problems.service ? (
        <p id={problemId} role="alert" className={styles.problem}>
          {t(problems.service)}
        </p>
      ) : null}
      <Radio.Group
        className={styles.options ?? ""}
        aria-labelledby={labelId}
        {...(problems.service ? { "aria-describedby": problemId } : {})}
        value={form.service}
        onChange={(event) => change({ service: event.target.value as ServiceCode })}
      >
        {options.map(({ service, total }) => (
          <Radio
            key={service}
            value={service}
            className={styles.option ?? ""}
            {...(problems.service ? { "aria-invalid": true } : {})}
          >
            <span className={styles.priced}>
              <span>{t(`service.${service}`)}</span>
              <span className={styles.strong}>{formatMoney(total)}</span>
            </span>
          </Radio>
        ))}
      </Radio.Group>
      {missing.map(({ service, reason }) => (
        <p key={`${service}-${reason}`} className={styles.quiet}>
          {[
            service ? `${t(`service.${service}`)}:` : "",
            t(`book.missing.${reason}`, { from: form.fromArea, to }),
          ]
            .join(" ")
            .trim()}
        </p>
      ))}
      {soonest === null ? null : (
        <p className={styles.quiet}>{t("book.service.until", { time: format.time(soonest) })}</p>
      )}
    </>
  );
}

function Price({ workflow }: { workflow: BookingWorkflow }) {
  const { t } = useLanguage();
  const { state, reload } = workflow.quote;
  switch (state.kind) {
    case "needsDetails":
      return <p role="status">{t("book.service.needsDetails")}</p>;
    case "offline":
      return <p role="status">{t("book.service.offline")}</p>;
    case "loading":
      return <p role="status">{t("book.service.loading")}</p>;
    case "failed":
      return (
        <div role="alert" className={styles.fields}>
          <p>{t("book.service.failed")}</p>
          <div>
            <Button onClick={reload}>{t("action.tryAgain")}</Button>
          </div>
        </div>
      );
    case "ready":
      return <Options workflow={workflow} quote={state.quote} />;
  }
}

export function ServiceFields({ workflow }: { workflow: BookingWorkflow }) {
  const { form, problems, change } = workflow;
  const { t } = useLanguage();
  const isAllowed = allowsPayOnDelivery(form.kind);
  return (
    <div className={styles.fields}>
      <Price workflow={workflow} />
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
    </div>
  );
}
