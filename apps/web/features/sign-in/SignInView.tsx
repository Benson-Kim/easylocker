"use client";

import {
  ClockCircleOutlined,
  CloseCircleFilled,
  DisconnectOutlined,
  LockOutlined,
} from "@ant-design/icons";
import { Button, Input } from "antd";
import { type SyntheticEvent, useEffect, useEffectEvent, useRef } from "react";

import { Field } from "../../components/Field";
import { Notice } from "../../components/Notice";
import { PageHeader } from "../../components/PageHeader";
import { formatReference } from "../../lib/format/reference";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { LanguageSwitch } from "../shell/LanguageSwitch";
import { CODE_LENGTH, isSignInField, type SignInMethod, type SignInRefusal } from "./model";
import styles from "./SignInView.module.css";
import type { SignInWorkflow } from "./useSignIn";

function RefusalNotice({ refusal, method }: { refusal: SignInRefusal; method: SignInMethod }) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const withWait = (body: string, until: number | null) =>
    until === null ? body : `${body} ${t("signIn.waitUntil", { time: format.time(until) })}`;
  switch (refusal.kind) {
    case "field":
      return null;
    case "wrong":
      return (
        <Notice
          tone="failed"
          Icon={CloseCircleFilled}
          title={t(`signIn.wrong.${method}.title`)}
          body={withWait(t(`signIn.wrong.${method}.body`), refusal.until)}
        />
      );
    case "expired":
      return (
        <Notice
          tone="attention"
          Icon={ClockCircleOutlined}
          title={t("signIn.expired.title")}
          body={t("signIn.expired.body")}
        />
      );
    case "passwordNeeded":
      return (
        <Notice
          tone="attention"
          Icon={LockOutlined}
          title={t("signIn.passwordNeeded.title")}
          body={t("signIn.passwordNeeded.body")}
        />
      );
    case "tooMany":
      return (
        <Notice
          tone="attention"
          Icon={ClockCircleOutlined}
          title={t("signIn.tooMany.title")}
          body={
            refusal.until === null
              ? t("signIn.tooMany.later")
              : t("signIn.tooMany.until", { time: format.time(refusal.until) })
          }
        />
      );
    case "unreachable":
      return (
        <Notice
          tone="attention"
          Icon={DisconnectOutlined}
          title={t("error.unreachable.title")}
          body={t("error.unreachable.body")}
        />
      );
    case "broken":
      return (
        <Notice
          tone="failed"
          Icon={CloseCircleFilled}
          title={t("signIn.broken.title")}
          body={withWait(
            refusal.reference
              ? `${t("error.support")} ${t("sync.refused.reference", { reference: formatReference(refusal.reference) })}`
              : t("error.supportNoReference"),
            refusal.until,
          )}
        />
      );
  }
}

function PasswordFields({ workflow }: { workflow: SignInWorkflow }) {
  const { t } = useLanguage();
  const { values, problems, change } = workflow;
  return (
    <>
      <Field label={t("signIn.email")} problem={problems.email && t(problems.email)}>
        {(control) => (
          <Input
            {...control}
            type="email"
            name="email"
            autoComplete="username"
            maxLength={254}
            value={values.email}
            onChange={(event) => change("email", event.target.value)}
          />
        )}
      </Field>
      <Field label={t("signIn.password")} problem={problems.password && t(problems.password)}>
        {(control) => (
          <Input
            {...control}
            type="password"
            name="password"
            autoComplete="current-password"
            maxLength={128}
            value={values.password}
            onChange={(event) => change("password", event.target.value)}
          />
        )}
      </Field>
    </>
  );
}

function PhoneField({ workflow }: { workflow: SignInWorkflow }) {
  const { t } = useLanguage();
  const { values, problems, change } = workflow;
  return (
    <Field
      label={t("signIn.phone")}
      hint={t("signIn.phone.hint")}
      problem={problems.phone && t(problems.phone)}
    >
      {(control) => (
        <Input
          {...control}
          type="tel"
          name="phone"
          autoComplete="tel"
          maxLength={32}
          value={values.phone}
          onChange={(event) => change("phone", event.target.value)}
        />
      )}
    </Field>
  );
}

function CodeField({ workflow }: { workflow: SignInWorkflow }) {
  const { t } = useLanguage();
  const { values, problems, isStaffCodeSent, isBusy } = workflow;
  const { change, choose, askForCode, askForStaffCode, changePhone } = workflow;
  return (
    <>
      <p role="status">
        {isStaffCodeSent
          ? t("signIn.staffCodeSent")
          : t("signIn.codeSent", { phone: values.phone.trim() })}
      </p>
      <Field label={t("signIn.code")} problem={problems.code && t(problems.code)}>
        {(control) => (
          <Input
            {...control}
            name="code"
            inputMode="numeric"
            autoComplete="one-time-code"
            maxLength={CODE_LENGTH + 2}
            autoFocus
            value={values.code}
            onChange={(event) => change("code", event.target.value)}
          />
        )}
      </Field>
      <div className={styles.choices}>
        <Button disabled={isBusy} onClick={isStaffCodeSent ? askForStaffCode : askForCode}>
          {t("signIn.newCode")}
        </Button>
        <Button
          disabled={isBusy}
          onClick={isStaffCodeSent ? () => choose("password") : changePhone}
        >
          {t(isStaffCodeSent ? "signIn.startAgain" : "signIn.changePhone")}
        </Button>
      </div>
    </>
  );
}

const METHODS = ["password", "phone"] as const;

export function SignInView(workflow: SignInWorkflow) {
  const {
    method,
    proof,
    refusal,
    isWaitingForCode,
    isStaffCodeSent,
    isBusy,
    change,
    choose,
    submit,
  } = workflow;
  const { t } = useLanguage();
  const action =
    method === "phone" && !isWaitingForCode ? t("signIn.sendCode") : t("signIn.submit");
  const form = useRef<HTMLFormElement>(null);
  const adoptTyped = useEffectEvent(() => {
    if (!form.current) return;
    for (const [name, value] of new FormData(form.current)) {
      if (isSignInField(name) && typeof value === "string" && value) change(name, value);
    }
  });
  // On a slow phone people, and password managers, fill the form before the page is ready.
  useEffect(() => adoptTyped(), []);
  const onSubmit = (event: SyntheticEvent) => {
    event.preventDefault();
    submit();
  };
  return (
    <>
      <header className={styles.bar}>
        <span className={styles.appName}>{t("app.name")}</span>
        <LanguageSwitch />
      </header>
      <main className={styles.page}>
        <PageHeader title={t("signIn.title")} />
        <div role="group" aria-label={t("signIn.method")} className={styles.choices}>
          {METHODS.map((one) => (
            <Button
              key={one}
              type={one === method ? "primary" : "default"}
              ghost={one === method}
              aria-pressed={one === method}
              disabled={isBusy}
              onClick={() => choose(one)}
            >
              {t(`signIn.method.${one}`)}
            </Button>
          ))}
        </div>
        {refusal ? <RefusalNotice refusal={refusal} method={proof} /> : null}
        {/* POST, so a submit before the page is ready never puts a password in the address bar. */}
        <form ref={form} method="post" noValidate className={styles.form} onSubmit={onSubmit}>
          {isWaitingForCode || isStaffCodeSent ? (
            <CodeField workflow={workflow} />
          ) : method === "password" ? (
            <PasswordFields workflow={workflow} />
          ) : (
            <PhoneField workflow={workflow} />
          )}
          <Button type="primary" htmlType="submit" loading={isBusy}>
            {action}
          </Button>
        </form>
        {method === "password" && !isStaffCodeSent ? (
          <div className={styles.form}>
            <p>{t("signIn.forgotten.body")}</p>
            <Button disabled={isBusy} onClick={() => choose("phone")}>
              {t("signIn.forgotten.action")}
            </Button>
          </div>
        ) : null}
        <p className={styles.quiet}>{t("signIn.help")}</p>
      </main>
    </>
  );
}
