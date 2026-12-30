"use client";

import { Button, Input } from "antd";
import { useState } from "react";

import type { ConflictChoice } from "../../components/ConflictField";
import { EditConflict } from "../../components/EditConflict";
import { Field } from "../../components/Field";
import { WriteProblem } from "../../components/WriteProblem";
import { useMutation } from "../../lib/api/useMutation";
import { formatPhone, phoneInField } from "../../lib/format/phone";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Account.module.css";
import { changedDetails, type Detail, DETAILS, detailLabels, detailsForm } from "./model";
import type { AccountDetails, AccountPort } from "./port";

export interface DetailsFormProps {
  port: NonNullable<AccountPort["details"]>;
  account: AccountDetails;
  online: boolean;
  startsWith?: Partial<Record<Detail, string>> | undefined;
}

const types = { name: "text", phone: "tel", email: "email" } as const;
const known = { name: "name", phone: "tel", email: "email" } as const;

export default function DetailsForm({ port, account, online, startsWith }: DetailsFormProps) {
  const { t } = useLanguage();
  const [base, setBase] = useState(account);
  const [form, setForm] = useState({ ...detailsForm(account), ...startsWith });
  const [choices, setChoices] = useState<Partial<Record<Detail, ConflictChoice>>>({});
  const [said, setSaid] = useState<"edit.reloaded" | "edit.discarded" | "account.saved" | null>(
    null,
  );
  const saving = useMutation(port.save, () => setSaid("account.saved"));
  const failure = saving.state.kind === "failed" ? saving.state.failure : null;
  const isUnknown = failure !== null && !failure.isRefusal;
  const isBusy = saving.state.kind === "running";
  const theirs = failure?.problem.code === "stale_version" ? port.inClash(failure.problem) : null;
  const takeOver = (keepsMine: (detail: Detail) => boolean, isKept: boolean) => {
    if (!theirs) return;
    const mine = changedDetails(form, base).filter(keepsMine);
    setForm({
      ...detailsForm(theirs),
      ...Object.fromEntries(mine.map((detail) => [detail, form[detail]])),
    });
    setBase(theirs);
    setSaid(isKept ? "edit.reloaded" : "edit.discarded");
    saving.reset();
  };
  if (theirs) {
    const saved = detailsForm(theirs);
    const shown = (detail: Detail, value: string) =>
      detail === "phone" ? formatPhone(value) : value;
    const savedAt = failure?.problem.clash?.saved_at;
    return (
      <EditConflict
        title={t("account.clash.title")}
        body={(time) => t("account.clash.body", { time })}
        savedAt={savedAt ? Date.parse(savedAt) : null}
        parts={changedDetails(form, base).map((detail) => ({
          part: detail,
          label: t(detailLabels[detail]),
          mine: shown(detail, form[detail]),
          theirs: shown(detail, saved[detail]),
        }))}
        choices={choices}
        sources={(time) => ({
          mine: t("edit.conflict.youTyped"),
          theirs: t("admin.savedAt", { time }),
        })}
        onChoose={(detail, choice) => setChoices((before) => ({ ...before, [detail]: choice }))}
        onKeep={() => takeOver((detail) => choices[detail] !== "theirs", true)}
        onDiscard={() => takeOver(() => false, false)}
      />
    );
  }
  return (
    <form
      noValidate
      className={styles.form}
      onSubmit={(event) => {
        event.preventDefault();
        if (changedDetails(form, base).length > 0) {
          void saving.run({ version: base.version, ...form });
        }
      }}
    >
      {said ? <p role="status">{t(said)}</p> : null}
      {DETAILS.map((detail) => (
        <Field
          key={detail}
          label={t(detailLabels[detail])}
          hint={detail === "phone" ? t("account.phone.hint") : undefined}
        >
          {(control) => (
            <Input
              {...control}
              type={types[detail]}
              autoComplete={known[detail]}
              disabled={!online || isBusy || isUnknown}
              value={detail === "phone" ? phoneInField(form.phone) : form[detail]}
              onChange={(event) => {
                setForm((before) => ({ ...before, [detail]: event.target.value }));
                setSaid(null);
              }}
            />
          )}
        </Field>
      ))}
      {failure ? (
        <WriteProblem
          problem={
            failure.isRefusal
              ? { kind: "broken", reference: failure.problem.reference }
              : { kind: "unknown" }
          }
        />
      ) : null}
      <Button type="primary" htmlType="submit" disabled={!online} loading={isBusy}>
        {t(isUnknown ? "parcel.action.checkAgain" : "recipients.save")}
      </Button>
    </form>
  );
}
