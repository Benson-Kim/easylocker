"use client";

import { Button, Input, Radio } from "antd";
import { useEffect, useId, useRef } from "react";

import { DialogActions } from "../../components/DialogActions";
import { Field } from "../../components/Field";
import { ProblemText } from "../../components/ProblemText";
import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { LONGEST } from "../../lib/format/limits";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { ProblemNotice } from "./ProblemNotice";
import styles from "./ParcelDetail.module.css";
import { CANCEL_REASONS, type CancelReason } from "./port";
import type { ParcelAction, ParcelDetailWorkflow } from "./useParcelDetail";

type Dialog = ParcelDetailWorkflow["dialog"];

function CancelFields(props: Dialog) {
  const { reason, isReasonMissing, note, setReason, setNote } = props;
  /** Asking again has to be about the very same thing. */
  const isFixed = props.isBusy || props.isUnknown;
  const { t } = useLanguage();
  const problemId = useId();
  const reasons = useRef<HTMLFieldSetElement>(null);
  useEffect(() => {
    if (isReasonMissing) reasons.current?.querySelector("input")?.focus();
  }, [isReasonMissing]);
  const marked = isReasonMissing ? { "aria-invalid": true, "aria-describedby": problemId } : {};
  return (
    <>
      <fieldset ref={reasons} className={styles.reasons} disabled={isFixed}>
        <legend className={styles.legend}>{t("cancel.reason")}</legend>
        <Radio.Group
          className={styles.options ?? ""}
          disabled={isFixed}
          value={reason}
          onChange={(event) => setReason(event.target.value as CancelReason)}
        >
          {CANCEL_REASONS.map((value) => (
            <Radio key={value} value={value} {...marked}>
              {t(`cancel.reason.${value}`)}
            </Radio>
          ))}
        </Radio.Group>
        {isReasonMissing ? (
          <ProblemText id={problemId}>{t("cancel.problem.reason")}</ProblemText>
        ) : null}
      </fieldset>
      <Field label={t("cancel.note")} limit={{ value: note, longest: LONGEST.note }}>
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
    </>
  );
}

export interface ParcelActionDialogProps {
  dialog: Dialog;
  action: ParcelAction;
  onClosed: () => void;
}

export function ParcelActionDialog({ dialog, action, onClosed }: ParcelActionDialogProps) {
  const { t } = useLanguage();
  const keep = useRef<HTMLButtonElement>(null);
  const fields = useRef<HTMLDivElement>(null);
  const confirm = () => {
    dialog.confirm();
    fields.current?.querySelector<HTMLElement>("textarea[aria-invalid=true]")?.focus();
  };
  const { problem, isBusy, isUnknown, isStillPossible, refund } = dialog;
  return (
    <ResponsiveDialog
      open={dialog.open === action}
      title={t(`${action}.title`)}
      safeAction={keep}
      isBusy={isBusy}
      onClose={dialog.close}
      onClosed={onClosed}
    >
      <p>{t(`${action}.consequence`)}</p>
      {action === "cancel" && isStillPossible && refund ? (
        <p>{t("cancel.refund", { amount: refund })}</p>
      ) : null}
      {problem ? <ProblemNotice problem={problem} /> : null}
      {action === "cancel" && (isStillPossible || isUnknown) ? (
        <div ref={fields} className={styles.dialogFields}>
          <CancelFields {...dialog} />
        </div>
      ) : null}
      {isStillPossible || isUnknown ? (
        <DialogActions
          isDanger
          confirm={t(`${action}.confirm`)}
          keep={t(`${action}.keep`)}
          isBusy={isBusy}
          isUnknown={isUnknown}
          safeAction={keep}
          onConfirm={confirm}
          onClose={dialog.close}
        />
      ) : (
        <Button ref={keep} type="primary" onClick={dialog.close}>
          {t("action.close")}
        </Button>
      )}
    </ResponsiveDialog>
  );
}
