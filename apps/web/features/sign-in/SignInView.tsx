"use client";

import {
  ClockCircleOutlined,
  CloseCircleFilled,
  DisconnectOutlined,
  EditOutlined,
  EyeInvisibleOutlined,
  EyeOutlined,
  LockOutlined,
} from "@ant-design/icons";
import { Button, Input } from "antd";
import { type SyntheticEvent, useEffect, useEffectEvent, useRef, useState } from "react";

import { Choice } from "../../components/Choice";
import { Field } from "../../components/Field";
import { Notice } from "../../components/Notice";
import { PageHeader } from "../../components/PageHeader";
import { StepBack } from "../../components/StepHeader";
import { formatPhone } from "../../lib/format/phone";
import { formatReference } from "../../lib/format/reference";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { PublicPage } from "../shell/PublicPage";
import { codeIn, isSignInField, type SignInMethod, type SignInRefusal } from "./model";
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
  const [isShown, setIsShown] = useState(false);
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
          <div className={styles.secret}>
            <Input
              {...control}
              type={isShown ? "text" : "password"}
              name="password"
              autoComplete="current-password"
              maxLength={128}
              value={values.password}
              onChange={(event) => change("password", event.target.value)}
            />
            <Button
              aria-label={t("signIn.showPassword")}
              aria-pressed={isShown}
              icon={isShown ? <EyeInvisibleOutlined aria-hidden /> : <EyeOutlined aria-hidden />}
              onClick={() => setIsShown((shown) => !shown)}
            />
          </div>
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

/** Long enough for the whole message, which people copy more easily than six digits of it. */
const LONGEST_MESSAGE = 1_000;

function CodeField({ workflow }: { workflow: SignInWorkflow }) {
  const { t } = useLanguage();
  const { values, problems, isStaffCodeSent, change } = workflow;
  return (
    <>
      <p role="status">
        {isStaffCodeSent
          ? t("signIn.staffCodeSent")
          : t("signIn.codeSent", { phone: formatPhone(values.phone) })}
      </p>
      <Field label={t("signIn.code")} problem={problems.code && t(problems.code)}>
        {(control) => (
          <Input
            {...control}
            name="code"
            inputMode="numeric"
            autoComplete="one-time-code"
            maxLength={LONGEST_MESSAGE}
            autoFocus
            value={values.code}
            onChange={(event) => change("code", event.target.value)}
            onPaste={(event) => {
              // The field would join the lines of the message, and the numbers on them.
              const code = codeIn(event.clipboardData.getData("text"));
              if (code === null) return;
              event.preventDefault();
              change("code", code);
            }}
          />
        )}
      </Field>
    </>
  );
}

const METHODS = ["phone", "password"] as const;

export function SignInView({
  isTextKept = false,
  ...workflow
}: SignInWorkflow & { isTextKept?: boolean }) {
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
    online,
    changePhone,
    askForCode,
    askForStaffCode,
    recallMethod,
    corrections,
  } = workflow;
  const { t } = useLanguage();
  const isCodeStep = isWaitingForCode || isStaffCodeSent;
  const action = method === "phone" && !isCodeStep ? t("signIn.sendCode") : t("signIn.submit");
  const form = useRef<HTMLFormElement>(null);
  const adoptTyped = useEffectEvent(() => {
    if (!form.current) return;
    let isEmpty = true;
    for (const [name, value] of new FormData(form.current)) {
      if (!isSignInField(name) || typeof value !== "string" || !value) continue;
      isEmpty = false;
      change(name, value);
    }
    if (isEmpty) recallMethod();
  });
  // On a slow phone people, and password managers, fill the form before the page is ready.
  useEffect(() => adoptTyped(), []);
  useEffect(() => {
    if (corrections > 0) form.current?.querySelector<HTMLElement>("[aria-invalid=true]")?.focus();
  }, [corrections]);
  const onSubmit = (event: SyntheticEvent) => {
    event.preventDefault();
    submit();
  };
  return (
    <PublicPage
      banner={
        online ? null : (
          <Notice
            banner
            tone="attention"
            Icon={DisconnectOutlined}
            title={t("signIn.offline.title")}
            body={t("signIn.offline.body")}
          />
        )
      }
    >
      {isCodeStep ? (
        <StepBack
          label={t(isStaffCodeSent ? "signIn.startAgain" : "signIn.changePhone")}
          onClick={isStaffCodeSent ? () => choose("password") : changePhone}
        />
      ) : null}
      <PageHeader title={t(isCodeStep ? "signIn.codeTitle" : "signIn.title")} />
      {isTextKept ? (
        <Notice
          tone="neutral"
          Icon={EditOutlined}
          title={t("signIn.kept.title")}
          body={t("signIn.kept.body")}
        />
      ) : null}
      {isCodeStep ? null : (
        <Choice
          label={t("signIn.method")}
          value={method}
          isDisabled={isBusy}
          options={METHODS.map((value) => ({ value, label: t(`signIn.method.${value}`) }))}
          onChange={choose}
        />
      )}
      {refusal ? <RefusalNotice refusal={refusal} method={proof} /> : null}
      {/* POST, so a submit before the page is ready never puts a password in the address bar. */}
      <form ref={form} method="post" noValidate className={styles.form} onSubmit={onSubmit}>
        {isCodeStep ? (
          <CodeField workflow={workflow} />
        ) : method === "password" ? (
          <PasswordFields workflow={workflow} />
        ) : (
          <PhoneField workflow={workflow} />
        )}
        <Button type="primary" htmlType="submit" loading={isBusy} disabled={!online}>
          {action}
        </Button>
        {online ? null : <p className={styles.quiet}>{t("signIn.offline.button")}</p>}
      </form>
      {isCodeStep ? (
        <Button
          disabled={isBusy || !online}
          onClick={isStaffCodeSent ? askForStaffCode : askForCode}
        >
          {t("signIn.newCode")}
        </Button>
      ) : null}
      {method === "password" && !isStaffCodeSent ? (
        <div className={styles.other}>
          <p>{t("signIn.forgotten.body")}</p>
          <Button disabled={isBusy} onClick={() => choose("phone")}>
            {t("signIn.forgotten.action")}
          </Button>
        </div>
      ) : null}
      <p className={styles.quiet}>{t("signIn.help")}</p>
    </PublicPage>
  );
}
