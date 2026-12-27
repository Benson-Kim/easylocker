"use client";

import "../../lib/i18n/admin";

import { Button, Input, Skeleton } from "antd";
import { useEffect, useRef } from "react";

import { EditConflict } from "../../components/EditConflict";
import { FailureState } from "../../components/FailureState";
import { Field } from "../../components/Field";
import { FocusOnShow } from "../../components/FocusOnShow";
import { OfflineNote } from "../../components/OfflineNote";
import { BackLink, PageHeader } from "../../components/PageHeader";
import { SignInAgain } from "../../components/SignInAgain";
import { WriteProblem } from "../../components/WriteProblem";
import { phoneInField } from "../../lib/format/phone";
import { LONGEST } from "../../lib/format/limits";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { type ContactForm, formOf, partLabels, partWords } from "./model";
import styles from "./Organisation.module.css";
import type { ContactClash, OrganisationFormWorkflow } from "./useOrganisationForm";

type Workflow = OrganisationFormWorkflow & { form: ContactForm };

function Clash({ workflow, clash }: { workflow: Workflow; clash: ContactClash }) {
  const { t } = useLanguage();
  const { form, choices, choose, keepMine, discardMine } = workflow;
  const { theirs, parts, others, savedAt } = clash;
  const nothing = t("recipients.address.none");
  const saved = formOf(theirs);
  return (
    <EditConflict
      title={t("organisation.clash.title")}
      body={(time) => t("organisation.clash.body", { time })}
      savedAt={savedAt}
      parts={parts.map((part) => ({
        part,
        label: t(partLabels[part]),
        mine: partWords(form, part) || nothing,
        theirs: partWords(saved, part) || nothing,
      }))}
      others={others.map((part) => ({
        label: t(partLabels[part]),
        value: partWords(saved, part) || nothing,
      }))}
      choices={choices}
      onChoose={choose}
      onKeep={keepMine}
      onDiscard={discardMine}
    />
  );
}

function Inputs({ workflow }: { workflow: Workflow }) {
  const { form, problems, isFixed, change, asksPhoneAgain } = workflow;
  const { t } = useLanguage();
  const phone = (name: "phone" | "phoneAgain") => ({
    type: "tel",
    autoComplete: "off",
    maxLength: 32,
    disabled: isFixed,
    value: phoneInField(form[name]),
    onChange: (event: { target: { value: string } }) => change(name, event.target.value),
  });
  return (
    <>
      <Field
        label={t("signIn.phone")}
        hint={t("register.phone.hint")}
        problem={problems.phone && t(problems.phone)}
      >
        {(control) => <Input {...control} {...phone("phone")} />}
      </Field>
      {asksPhoneAgain ? (
        <Field label={t("book.phoneAgain")} problem={problems.phoneAgain && t(problems.phoneAgain)}>
          {(control) => <Input {...control} {...phone("phoneAgain")} />}
        </Field>
      ) : null}
      <Field label={t("recipients.email")} problem={problems.email && t(problems.email)}>
        {(control) => (
          <Input
            {...control}
            type="email"
            autoComplete="off"
            maxLength={254}
            disabled={isFixed}
            value={form.email}
            onChange={(event) => change("email", event.target.value)}
          />
        )}
      </Field>
      <Field
        label={t("recipients.address")}
        hint={t("register.address.hint")}
        problem={problems.address && t(problems.address)}
        limit={{ value: form.address, longest: LONGEST.address }}
      >
        {(control) => (
          <Input.TextArea
            {...control}
            rows={3}
            disabled={isFixed}
            value={form.address}
            onChange={(event) => change("address", event.target.value)}
          />
        )}
      </Field>
    </>
  );
}

function Form({ workflow }: { workflow: Workflow }) {
  const { trouble, clash, reloaded, online, isBusy, corrections, signInHref } = workflow;
  const { t } = useLanguage();
  const page = useRef<HTMLFormElement>(null);
  const isFieldWrong = trouble?.kind === "field";
  useEffect(() => {
    if (corrections > 0 || isFieldWrong) {
      page.current?.querySelector<HTMLElement>("[aria-invalid=true]")?.focus();
    }
  }, [corrections, isFieldWrong]);
  if (clash) return <Clash workflow={workflow} clash={clash} />;
  return (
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
      {trouble?.kind === "signInAgain" ? (
        <SignInAgain body={t("admin.signInAgain.body")} href={signInHref} />
      ) : trouble && trouble.kind !== "field" ? (
        <WriteProblem problem={trouble} />
      ) : null}
      {online ? null : <OfflineNote>{t("organisation.edit.offline")}</OfflineNote>}
      <Inputs workflow={workflow} />
      <div className={styles.actions}>
        <Button type="primary" htmlType="submit" loading={isBusy} disabled={!online}>
          {t(trouble?.kind === "unknown" ? "parcel.action.checkAgain" : "recipients.save")}
        </Button>
        <Button disabled={isBusy} onClick={workflow.cancel}>
          {t("recipients.cancel")}
        </Button>
      </div>
    </form>
  );
}

export function OrganisationFormView(workflow: OrganisationFormWorkflow) {
  const { state, form, reload } = workflow;
  const { t } = useLanguage();
  const back = { href: pages.organisation.path, label: t("nav.organisation") };
  if (state.kind === "failed" && !form) {
    return (
      <>
        <BackLink {...back} />
        <FailureState
          failure={state.failure}
          title={t("organisation.error.title")}
          body={t("organisation.error.body")}
          onRetry={reload}
        />
      </>
    );
  }
  return (
    <div className={styles.page}>
      <PageHeader back={back} title={t("organisation.edit")} />
      {form ? (
        <Form workflow={{ ...workflow, form }} />
      ) : (
        <>
          <p role="status">{t("organisation.loading")}</p>
          <div aria-hidden>
            <Skeleton active={false} paragraph={{ rows: 5 }} />
          </div>
        </>
      )}
    </div>
  );
}
