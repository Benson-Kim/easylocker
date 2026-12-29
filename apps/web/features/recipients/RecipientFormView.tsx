"use client";

import { CloseCircleFilled, DeleteOutlined, EditOutlined, ReloadOutlined } from "@ant-design/icons";
import { Button, Input, Skeleton } from "antd";
import { useEffect, useId, useRef } from "react";

import { ConflictField } from "../../components/ConflictField";
import { FailureState } from "../../components/FailureState";
import { DetailList } from "../../components/DetailList";
import { Field } from "../../components/Field";
import { FocusOnShow } from "../../components/FocusOnShow";
import { Notice } from "../../components/Notice";
import { OfflineNote } from "../../components/OfflineNote";
import { BackLink, PageHeader } from "../../components/PageHeader";
import { DialogActions } from "../../components/DialogActions";
import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { WriteProblem } from "../../components/WriteProblem";
import { phoneInField } from "../../lib/format/phone";
import { holdsPhone } from "../../lib/format/phonesInText";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { LONGEST } from "../../lib/format/limits";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { formOf, partOf, type RecipientForm } from "./model";
import styles from "./Recipients.module.css";
import type { RecipientClash, RecipientFormWorkflow } from "./useRecipientForm";

const fields = [
  { name: "name", label: "parcel.recipient.name", type: "text", longest: LONGEST.recipientName },
  {
    name: "phone",
    label: "signIn.phone",
    type: "tel",
    maxLength: 24,
    hint: "recipients.phone.hint",
  },
  { name: "phoneAgain", label: "book.phoneAgain", type: "tel", maxLength: 24 },
  { name: "email", label: "recipients.email", type: "email", maxLength: 254 },
] as const;

const addressFields = [
  { name: "area", label: "book.place.area", longest: 200, hint: "book.toArea.hint" },
  { name: "address", label: "book.address", longest: LONGEST.address, hint: "book.address.hint" },
  { name: "landmark", label: "recipients.landmark", longest: LONGEST.landmark },
] as const;

type Workflow = RecipientFormWorkflow & { form: RecipientForm };

function Inputs({ workflow }: { workflow: Workflow }) {
  const { form, areas, problems, isFixed, asksPhoneAgain, change } = workflow;
  const { t } = useLanguage();
  const areaList = useId();
  const shown = fields.filter(({ name }) => name !== "phoneAgain" || asksPhoneAgain);
  return (
    <>
      <datalist id={areaList}>
        {areas?.map((area) => (
          <option key={area} value={area} />
        ))}
      </datalist>
      {shown.map(({ name, label, type, ...rest }) => {
        const problem = problems[name];
        return (
          <Field
            key={name}
            label={t(label)}
            hint={"hint" in rest ? t(rest.hint) : undefined}
            problem={problem && t(problem)}
            warning={name === "name" && holdsPhone(form.name) ? t("field.holdsPhone") : null}
            {...("longest" in rest ? { limit: { value: form[name], longest: rest.longest } } : {})}
          >
            {(control) => (
              <Input
                {...control}
                type={type}
                autoComplete="off"
                maxLength={"maxLength" in rest ? rest.maxLength : undefined}
                disabled={isFixed}
                value={type === "tel" ? phoneInField(form[name]) : form[name]}
                onChange={(event) => change(name, event.target.value)}
              />
            )}
          </Field>
        );
      })}
      <fieldset className={styles.group} disabled={isFixed}>
        <legend className={styles.legend}>{t("recipients.addressOptional")}</legend>
        {addressFields.map(({ name, label, longest, ...rest }) => {
          const problem = problems[name];
          return (
            <Field
              key={name}
              label={t(label)}
              hint={"hint" in rest ? t(rest.hint) : undefined}
              problem={problem && t(problem)}
              warning={holdsPhone(form[name]) ? t("field.holdsPhone") : null}
              limit={{ value: form[name], longest }}
            >
              {(control) => (
                <Input
                  {...control}
                  {...(name === "area" ? { list: areaList } : {})}
                  autoComplete="off"
                  value={form[name]}
                  onChange={(event) => change(name, event.target.value)}
                />
              )}
            </Field>
          );
        })}
      </fieldset>
    </>
  );
}

const partLabels = {
  name: "parcel.recipient.name",
  phone: "signIn.phone",
  email: "recipients.email",
  address: "recipients.address",
} as const;

function Clash({ workflow, clash }: { workflow: Workflow; clash: RecipientClash }) {
  const { form, choose, keepMine, discardMine } = workflow;
  const { t } = useLanguage();
  const format = useTimeFormat();
  const { savedAt, theirs, parts, others, choices } = clash;
  // The server says when, and not who.
  const name = t("person.inTeam");
  const time = savedAt === null ? "–" : format.time(savedAt);
  return (
    <>
      <FocusOnShow>
        <Notice
          tone="attention"
          Icon={EditOutlined}
          title={t("recipients.clash.title")}
          body={t("recipients.clash.body", { name, time })}
        />
      </FocusOnShow>
      {parts.map((part) => (
        <ConflictField
          key={part}
          label={t(partLabels[part])}
          mine={partOf(form, part) || t("recipients.address.none")}
          theirs={partOf(formOf(theirs), part) || t("recipients.address.none")}
          theirName={t("person.inTeam.inSentence")}
          theirTime={time}
          value={choices[part] ?? "mine"}
          onChange={(choice) => choose(part, choice)}
        />
      ))}
      {others.length > 0 ? (
        <div className={styles.stack}>
          <p>{t("recipients.clash.also")}</p>
          <DetailList
            items={others.map((part) => ({
              label: t(partLabels[part]),
              value: partOf(formOf(theirs), part) || t("recipients.address.none"),
            }))}
          />
        </div>
      ) : null}
      <div className={styles.actions}>
        <Button type="primary" icon={<ReloadOutlined aria-hidden />} onClick={keepMine}>
          {t("edit.conflict.keep")}
        </Button>
        <Button onClick={discardMine}>{t("edit.conflict.discard")}</Button>
      </div>
    </>
  );
}

function Removal({ workflow }: { workflow: Workflow }) {
  const { removal, form, online, isBusy } = workflow;
  const { t } = useLanguage();
  const opener = useRef<HTMLButtonElement>(null);
  const keep = useRef<HTMLButtonElement>(null);
  if (!removal) return null;
  const { problem } = removal;
  return (
    <div className={styles.removal}>
      <Button
        ref={opener}
        danger
        disabled={!online || isBusy}
        icon={<DeleteOutlined aria-hidden />}
        onClick={removal.ask}
      >
        {t("recipients.delete")}
      </Button>
      <ResponsiveDialog
        open={removal.isAsking}
        title={t("recipients.delete.title", { name: form.name.trim() })}
        safeAction={keep}
        isBusy={removal.isBusy}
        onClose={removal.close}
        onClosed={() => opener.current?.focus()}
      >
        <p>{t("recipients.delete.consequence")}</p>
        {problem && problem.kind !== "alreadySaved" && problem.kind !== "field" ? (
          <WriteProblem problem={problem} />
        ) : null}
        <DialogActions
          isDanger
          confirm={t("recipients.delete.confirm")}
          keep={t("recipients.delete.keep")}
          isBusy={removal.isBusy}
          isUnknown={problem?.kind === "unknown"}
          safeAction={keep}
          onConfirm={removal.confirm}
          onClose={removal.close}
        />
      </ResponsiveDialog>
    </div>
  );
}

function Form({ workflow, onCancel }: { workflow: Workflow; onCancel: () => void }) {
  const { problem, clash, reloaded, online, isBusy, corrections, isOpening, openTrouble } =
    workflow;
  const { t } = useLanguage();
  const page = useRef<HTMLFormElement>(null);
  useEffect(() => {
    if (corrections > 0) page.current?.querySelector<HTMLElement>("[aria-invalid=true]")?.focus();
  }, [corrections]);
  if (clash) return <Clash workflow={workflow} clash={clash} />;
  const isKnownProblem = problem?.kind === "alreadySaved" || problem?.kind === "field";
  return (
    <>
      <form
        ref={page}
        noValidate
        className={styles.form}
        onSubmit={(event) => {
          event.preventDefault();
          workflow.save();
        }}
      >
        {reloaded ? (
          <FocusOnShow>
            <p role="status" className={styles.reloaded}>
              {t(reloaded === "kept" ? "edit.reloaded" : "edit.discarded")}
            </p>
          </FocusOnShow>
        ) : null}
        {problem && !isKnownProblem ? <WriteProblem problem={problem} /> : null}
        {online ? null : <OfflineNote>{t("recipients.form.offline")}</OfflineNote>}
        <Inputs workflow={workflow} />
        {problem?.kind === "alreadySaved" && openTrouble ? (
          <Notice
            tone="failed"
            Icon={CloseCircleFilled}
            title={t(`recipients.${openTrouble}.title`)}
            body={t(`recipients.${openTrouble}.body`)}
          />
        ) : null}
        <div className={styles.actions}>
          {problem?.kind === "alreadySaved" ? (
            <Button type="primary" loading={isOpening} onClick={workflow.openSaved}>
              {t("recipients.openSaved")}
            </Button>
          ) : (
            <Button type="primary" htmlType="submit" loading={isBusy} disabled={!online}>
              {t(problem?.kind === "unknown" ? "parcel.action.checkAgain" : "recipients.save")}
            </Button>
          )}
          <Button disabled={isBusy} onClick={onCancel}>
            {t("recipients.cancel")}
          </Button>
        </div>
      </form>
      <Removal workflow={workflow} />
    </>
  );
}

export function RecipientFormView(props: RecipientFormWorkflow & { onCancel: () => void }) {
  const { onCancel, ...workflow } = props;
  const { state, form, isNew, reload } = workflow;
  const { t } = useLanguage();
  const back = { href: pages.recipients.path, label: t("nav.recipients") };
  if (state.kind === "failed") {
    const isGone = state.failure.kind === "notFound";
    return (
      <>
        <BackLink {...back} />
        <FailureState
          failure={state.failure}
          title={t(isGone ? "recipients.gone.title" : "recipients.error.title")}
          body={t(isGone ? "recipients.gone.body" : "recipients.error.body")}
          onRetry={reload}
        />
      </>
    );
  }
  return (
    <div className={styles.page}>
      <PageHeader back={back} title={t(isNew ? "recipients.add" : "recipients.edit.title")} />
      {form ? (
        <Form workflow={{ ...workflow, form }} onCancel={onCancel} />
      ) : (
        <>
          <p role="status">{t("recipients.loadingOne")}</p>
          <div aria-hidden>
            <Skeleton active={false} paragraph={{ rows: 5 }} />
          </div>
        </>
      )}
    </div>
  );
}
