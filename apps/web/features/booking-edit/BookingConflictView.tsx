"use client";

import { CheckCircleFilled, EditOutlined, ReloadOutlined } from "@ant-design/icons";
import { Button, Input } from "antd";
import { useId } from "react";

import { ConflictField } from "../../components/ConflictField";
import { Notice } from "../../components/Notice";
import { PageHeader } from "../../components/PageHeader";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { formatTrackingNumber } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./BookingConflictView.module.css";
import {
  changedOnlyByMe,
  describeEditor,
  EDITABLE_FIELDS,
  type EditableField,
  fieldsTheyChanged,
} from "./model";
import type { useBookingConflict } from "./useBookingConflict";

type BookingConflictViewProps = ReturnType<typeof useBookingConflict> & {
  trackingNumber: string;
  recipientName: string;
};

export function BookingConflictView(props: BookingConflictViewProps) {
  const { trackingNumber, recipientName, edit, stage, conflicts, choiceFor, choose, type } = props;
  const { keepMyChoice, removeWhatITyped } = props;
  const messages = useLanguage();
  const { t, language } = messages;
  const format = useTimeFormat();
  const { saved, draft } = edit;
  const savedBy = describeEditor(saved.savedBy, messages);
  const savedAt = format.time(saved.savedAt);
  const isConflict = stage.kind === "conflict";
  const onlyMine = isConflict ? changedOnlyByMe(edit) : [];
  const theirFields = new Intl.ListFormat(language).format(
    fieldsTheyChanged(edit).map((field) => t(`edit.field.${field}.inSentence`)),
  );

  return (
    <>
      <PageHeader
        title={t("edit.title")}
        detail={
          <p className={styles.quiet}>
            {t("edit.subtitle", {
              code: formatTrackingNumber(trackingNumber),
              name: recipientName,
            })}
          </p>
        }
      />
      <div className={styles.form}>
        {isConflict ? (
          <Notice
            tone="attention"
            Icon={EditOutlined}
            title={t("edit.conflict.title")}
            body={t("edit.conflict.body", { name: savedBy, field: theirFields, time: savedAt })}
          />
        ) : (
          <p role="status" className={styles.reloaded}>
            <CheckCircleFilled aria-hidden /> {t(stage.kept ? "edit.reloaded" : "edit.discarded")}
          </p>
        )}
        {EDITABLE_FIELDS.map((field) =>
          conflicts.includes(field) ? (
            <ConflictField
              key={field}
              label={t(`edit.field.${field}`)}
              mine={draft[field]}
              theirs={saved.values[field]}
              theirName={savedBy}
              theirTime={savedAt}
              value={choiceFor(field)}
              onChange={(choice) => choose(field, choice)}
            />
          ) : (
            <PlainField
              key={field}
              field={field}
              value={draft[field]}
              hint={onlyMine.includes(field) ? t("edit.conflict.onlyYou") : null}
              onChange={(value) => type(field, value)}
            />
          ),
        )}
        {isConflict ? (
          <div className={styles.actions}>
            <Button type="primary" icon={<ReloadOutlined aria-hidden />} onClick={keepMyChoice}>
              {t("edit.conflict.keep")}
            </Button>
            <Button onClick={removeWhatITyped}>{t("edit.conflict.discard")}</Button>
          </div>
        ) : null}
      </div>
    </>
  );
}

function PlainField({
  field,
  value,
  hint,
  onChange,
}: {
  field: EditableField;
  value: string;
  hint: string | null;
  onChange: (value: string) => void;
}) {
  const { t } = useLanguage();
  const id = useId();
  const hintId = `${id}-hint`;
  return (
    <div className={styles.field}>
      <label htmlFor={id} className={styles.label}>
        {t(`edit.field.${field}`)}
      </label>
      <Input
        id={id}
        value={value}
        onChange={(event) => onChange(event.target.value)}
        {...(hint ? { "aria-describedby": hintId } : {})}
      />
      {hint ? (
        <p id={hintId} className={styles.quiet}>
          {hint}
        </p>
      ) : null}
    </div>
  );
}
