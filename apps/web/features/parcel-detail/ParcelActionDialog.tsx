"use client";

import { Button, Input, Radio } from "antd";
import { useRef } from "react";

import { Field } from "../../components/Field";
import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { ProblemNotice } from "./ProblemNotice";
import styles from "./ParcelDetail.module.css";
import { CANCEL_REASONS, type CancelReason } from "./port";
import type { ParcelAction, ParcelDetailWorkflow } from "./useParcelDetail";

type Dialog = ParcelDetailWorkflow["dialog"];

function CancelFields({ reason, note, setReason, setNote, isBusy }: Dialog) {
  const { t } = useLanguage();
  return (
    <>
      <fieldset className={styles.reasons} disabled={isBusy}>
        <legend className={styles.legend}>{t("cancel.reason")}</legend>
        <Radio.Group
          className={styles.options ?? ""}
          value={reason}
          onChange={(event) => setReason(event.target.value as CancelReason)}
          options={CANCEL_REASONS.map((value) => ({ value, label: t(`cancel.reason.${value}`) }))}
        />
      </fieldset>
      <Field label={t("cancel.note")}>
        {(control) => (
          <Input.TextArea
            {...control}
            maxLength={500}
            rows={2}
            disabled={isBusy}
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
  const { problem, isBusy, isStillPossible, refund } = dialog;
  return (
    <ResponsiveDialog
      open={dialog.open === action}
      title={t(`${action}.title`)}
      safeAction={keep}
      onClose={dialog.close}
      onClosed={onClosed}
    >
      <p>{t(`${action}.consequence`)}</p>
      {action === "cancel" && isStillPossible && refund ? (
        <p>{t("cancel.refund", { amount: refund })}</p>
      ) : null}
      {problem ? <ProblemNotice problem={problem} /> : null}
      {action === "cancel" && isStillPossible ? <CancelFields {...dialog} /> : null}
      <div className={styles.dialogActions}>
        <Button ref={keep} type="primary" onClick={dialog.close}>
          {t(isStillPossible ? `${action}.keep` : "action.close")}
        </Button>
        {isStillPossible ? (
          <Button danger loading={isBusy} onClick={dialog.confirm}>
            {t(problem?.kind === "unknown" ? "parcel.action.checkAgain" : `${action}.confirm`)}
          </Button>
        ) : null}
      </div>
    </ResponsiveDialog>
  );
}
