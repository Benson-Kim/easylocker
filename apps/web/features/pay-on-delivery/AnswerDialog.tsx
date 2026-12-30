"use client";

import { Input, Radio } from "antd";
import { useEffect, useId, useRef } from "react";

import { DialogActions } from "../../components/DialogActions";
import { Field } from "../../components/Field";
import { ProblemText } from "../../components/ProblemText";
import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { WriteProblem } from "../../components/WriteProblem";
import { formatMoney, formatTrackingNumber } from "../../lib/format/values";
import { LONGEST } from "../../lib/format/limits";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { tillWords } from "./model";
import styles from "./PayOnDelivery.module.css";
import { WAIVE_REASONS, type WaiveReason } from "./port";
import type { PayOnDeliveryWorkflow } from "./usePayOnDelivery";

type Dialog = PayOnDeliveryWorkflow["dialog"];

function WaiveFields(props: Dialog) {
  const { reason, note, missing, isBusy, isUnknown, setReason, setNote } = props;
  const { t } = useLanguage();
  const problemId = useId();
  const reasons = useRef<HTMLFieldSetElement>(null);
  const noteBox = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (missing === "reason") reasons.current?.querySelector("input")?.focus();
    if (missing === "note") noteBox.current?.querySelector("textarea")?.focus();
  }, [missing]);
  const isMissing = missing === "reason";
  const marked = isMissing ? { "aria-invalid": true, "aria-describedby": problemId } : {};
  const isFixed = isBusy || isUnknown;
  return (
    <>
      <fieldset ref={reasons} className={styles.reasons} disabled={isFixed}>
        <legend className={styles.legend}>{t("payOnDelivery.waive.reason")}</legend>
        <Radio.Group
          className={styles.options ?? ""}
          value={reason}
          disabled={isFixed}
          onChange={(event) => setReason(event.target.value as WaiveReason)}
        >
          {WAIVE_REASONS.map((value) => (
            <Radio key={value} value={value} {...marked}>
              {t(`payOnDelivery.reason.${value}`)}
            </Radio>
          ))}
        </Radio.Group>
        {isMissing ? <ProblemText id={problemId}>{t("cancel.problem.reason")}</ProblemText> : null}
      </fieldset>
      {reason === null ? null : (
        <div ref={noteBox}>
          <Field
            label={t(reason === "OTHER" ? "payOnDelivery.waive.why" : "payOnDelivery.waive.note")}
            problem={missing === "note" ? t("payOnDelivery.waive.noteNeeded") : null}
            limit={{ value: note, longest: LONGEST.note }}
          >
            {(control) => (
              <Input.TextArea
                {...control}
                rows={2}
                disabled={isFixed}
                value={note}
                onChange={(event) => setNote(event.target.value)}
              />
            )}
          </Field>
        </div>
      )}
    </>
  );
}

export interface AnswerDialogProps {
  dialog: Dialog;
  onClosed: () => void;
}

/** Asks once before an answer that cannot be taken back. */
export function AnswerDialog({ dialog, onClosed }: AnswerDialogProps) {
  const { t } = useLanguage();
  const goBack = useRef<HTMLButtonElement>(null);
  const { asking, isOpen, trouble, isBusy, isUnknown, close, confirm } = dialog;
  if (!asking) return null;
  const { kind, payment } = asking;
  const amount = formatMoney(payment.amount);
  const isDisputed = payment.status === "DISPUTED";
  return (
    <ResponsiveDialog
      open={isOpen}
      title={t(`payOnDelivery.${kind}.title`, { amount })}
      safeAction={goBack}
      isBusy={isBusy}
      onClose={close}
      onClosed={onClosed}
    >
      <p>
        {t("payOnDelivery.from", {
          name: payment.recipientName,
          number: formatTrackingNumber(payment.trackingNumber),
          till: tillWords(payment.till, { t }),
        })}
      </p>
      {kind === "waive" && isDisputed ? null : (
        <p className={styles.strong}>{t(`payOnDelivery.${kind}.check`)}</p>
      )}
      <p>{t(`payOnDelivery.${kind}.consequence`)}</p>
      {trouble ? <WriteProblem problem={trouble} /> : null}
      {kind === "waive" ? <WaiveFields {...dialog} /> : null}
      <DialogActions
        confirm={t(`payOnDelivery.${kind}.yes`)}
        keep={t("payOnDelivery.goBack")}
        isBusy={isBusy}
        isUnknown={isUnknown}
        safeAction={goBack}
        onConfirm={confirm}
        onClose={close}
      />
    </ResponsiveDialog>
  );
}
