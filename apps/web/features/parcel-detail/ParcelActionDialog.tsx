"use client";

import { CloseCircleFilled, QuestionCircleOutlined, SyncOutlined } from "@ant-design/icons";
import { Button, Input, Radio } from "antd";
import { useRef } from "react";

import { Field } from "../../components/Field";
import { Notice } from "../../components/Notice";
import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { formatReference } from "../../lib/format/reference";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { ActionProblem } from "./model";
import styles from "./ParcelDetail.module.css";
import { CANCEL_REASONS, type CancelReason } from "./port";
import type { ParcelAction, ParcelDetailWorkflow } from "./useParcelDetail";

function ProblemNotice({ problem }: { problem: ActionProblem }) {
  const { t } = useLanguage();
  const reference =
    problem.kind === "broken" && problem.reference
      ? t("sync.refused.reference", { reference: formatReference(problem.reference) })
      : "";
  const icons = {
    changed: SyncOutlined,
    tooLate: CloseCircleFilled,
    unknown: QuestionCircleOutlined,
    broken: CloseCircleFilled,
  } as const;
  const tones = {
    changed: "attention",
    tooLate: "failed",
    unknown: "unknown",
    broken: "failed",
  } as const;
  return (
    <Notice
      tone={tones[problem.kind]}
      Icon={icons[problem.kind]}
      title={t(`parcel.action.${problem.kind}.title`)}
      body={`${t(`parcel.action.${problem.kind}.body`)} ${reference}`.trim()}
    />
  );
}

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
  const { problem, isBusy, isStillPossible } = dialog;
  return (
    <ResponsiveDialog
      open={dialog.open === action}
      title={t(`${action}.title`)}
      safeAction={keep}
      onClose={dialog.close}
      onClosed={onClosed}
    >
      <p>{t(`${action}.consequence`)}</p>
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
