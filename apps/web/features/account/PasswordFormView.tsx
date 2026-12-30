"use client";

import "../../lib/i18n/admin";

import { CheckCircleFilled } from "@ant-design/icons";
import { Button, Input, Skeleton } from "antd";
import { useEffect, useRef } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { FailureState } from "../../components/FailureState";
import { Field } from "../../components/Field";
import { FocusOnShow } from "../../components/FocusOnShow";
import { Notice } from "../../components/Notice";
import { OfflineNote } from "../../components/OfflineNote";
import { BackLink, PageHeader } from "../../components/PageHeader";
import { SecretInput } from "../../components/SecretInput";
import { SignInAgain } from "../../components/SignInAgain";
import { useArrival } from "../../components/useArrival";
import { WriteProblem } from "../../components/WriteProblem";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import styles from "./Account.module.css";
import type { PasswordFormWorkflow } from "./usePasswordForm";

function Saved({ workflow }: { workflow: PasswordFormWorkflow }) {
  const { knowsEmail, signInAfterHref } = workflow;
  const { t } = useLanguage();
  const heading = useArrival();
  return (
    <div className={styles.page}>
      <PageHeader headingRef={heading} title={t("account.password.saved.title")} />
      <Notice
        tone="done"
        Icon={CheckCircleFilled}
        title={t("account.password.saved.everywhere")}
        body={t("account.password.saved.body")}
      />
      {knowsEmail ? null : <p>{t("account.password.saved.newEmail")}</p>}
      <div>
        <ButtonLink type="primary" href={signInAfterHref}>
          {t("account.password.saved.signIn")}
        </ButtonLink>
      </div>
    </div>
  );
}

function Fields({ workflow }: { workflow: PasswordFormWorkflow }) {
  const { form, problems, knowsEmail, needsCurrent, isBusy, isUnknown, type } = workflow;
  const { t } = useLanguage();
  const isFixed = isBusy || isUnknown;
  return (
    <>
      <Field
        label={t("account.password.email")}
        hint={knowsEmail ? undefined : t("account.password.emailHint")}
        problem={problems.email && t(problems.email)}
      >
        {(control) => (
          <Input
            {...control}
            type="email"
            name="email"
            autoComplete="username"
            maxLength={254}
            readOnly={knowsEmail}
            disabled={isFixed}
            value={form.email}
            onChange={(event) => type("email", event.target.value)}
          />
        )}
      </Field>
      {needsCurrent ? (
        <Field
          label={t("account.password.current")}
          problem={problems.current && t(problems.current)}
        >
          {(control) => (
            <SecretInput
              control={control}
              name="current"
              autoComplete="current-password"
              showLabel={t("signIn.showPassword")}
              isDisabled={isFixed}
              value={form.current}
              onChange={(value) => type("current", value)}
            />
          )}
        </Field>
      ) : null}
      <Field
        label={t("account.password.next")}
        hint={t("account.password.hint")}
        problem={problems.next && t(problems.next)}
      >
        {(control) => (
          <SecretInput
            control={control}
            name="next"
            autoComplete="new-password"
            showLabel={t("account.password.showNext")}
            isDisabled={isFixed}
            value={form.next}
            onChange={(value) => type("next", value)}
          />
        )}
      </Field>
    </>
  );
}

function Form({ workflow }: { workflow: PasswordFormWorkflow }) {
  const { trouble, corrections, online, isBusy, isUnknown, needsCurrent, isForgotten } = workflow;
  const { hasPassword, signInHref } = workflow;
  const { t } = useLanguage();
  const form = useRef<HTMLFormElement>(null);
  const isFieldWrong = trouble?.kind === "field";
  useEffect(() => {
    if (corrections > 0 || isFieldWrong) {
      form.current?.querySelector<HTMLElement>("[aria-invalid=true]")?.focus();
    }
  }, [corrections, isFieldWrong]);
  return (
    // POST, so a submit before the page is ready never puts a password in the address bar.
    <form
      ref={form}
      method="post"
      noValidate
      className={styles.form}
      onSubmit={(event) => {
        event.preventDefault();
        workflow.save();
      }}
    >
      {trouble?.kind === "signInAgain" ? (
        <FocusOnShow>
          <SignInAgain body={t("account.password.proof")} href={signInHref} />
        </FocusOnShow>
      ) : trouble && trouble.kind !== "field" ? (
        <WriteProblem problem={trouble} />
      ) : null}
      {isUnknown ? <p>{t("account.password.unknown")}</p> : null}
      {isForgotten && !trouble ? <p role="status">{t("account.password.forgotten")}</p> : null}
      {online ? null : <OfflineNote>{t("account.password.offline")}</OfflineNote>}
      <Fields workflow={workflow} />
      <p>{t("account.password.consequence")}</p>
      <div className={styles.actions}>
        <Button type="primary" htmlType="submit" loading={isBusy} disabled={!online}>
          {t(isUnknown ? "parcel.action.checkAgain" : "account.password.save")}
        </Button>
        {hasPassword && needsCurrent ? (
          <Button disabled={isBusy || isUnknown} onClick={workflow.forget}>
            {t("account.password.forget")}
          </Button>
        ) : null}
        <ButtonLink href={pages.account.path}>{t("recipients.cancel")}</ButtonLink>
      </div>
    </form>
  );
}

export function PasswordFormView(workflow: PasswordFormWorkflow) {
  const { state, reload, isSaved, hasPassword } = workflow;
  const { t } = useLanguage();
  const back = { href: pages.account.path, label: t("nav.account") };
  if (isSaved) return <Saved workflow={workflow} />;
  if (state.kind === "failed") {
    return (
      <>
        <BackLink {...back} />
        <FailureState
          failure={state.failure}
          title={t("account.error.title")}
          body={t("organisation.error.body")}
          onRetry={reload}
        />
      </>
    );
  }
  const isReady = state.kind === "ready";
  return (
    <div className={styles.page}>
      <PageHeader
        back={back}
        title={t(isReady && !hasPassword ? "account.password.set" : "account.password.change")}
      />
      {isReady ? (
        <Form workflow={workflow} />
      ) : (
        <>
          <p role="status">{t("account.loading")}</p>
          <div aria-hidden>
            <Skeleton active={false} paragraph={{ rows: 4 }} />
          </div>
        </>
      )}
    </div>
  );
}
