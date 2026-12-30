"use client";

import { DisconnectOutlined, StopOutlined } from "@ant-design/icons";
import { Button, Input, Radio } from "antd";
import { useEffect, useId, useRef } from "react";

import { DocumentUpload } from "../../components/DocumentUpload";
import { Field } from "../../components/Field";
import { Notice } from "../../components/Notice";
import { OfflineNote } from "../../components/OfflineNote";
import { StepBack, StepHeader } from "../../components/StepHeader";
import { WriteProblem } from "../../components/WriteProblem";
import { LONGEST } from "../../lib/format/limits";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { PublicPage } from "../shell/PublicPage";
import type { SellerField } from "./model";
import type { LegalType } from "./port";
import styles from "./Registration.module.css";
import { troubleWords } from "./troubleWords";
import type { RegisterWorkflow } from "./useRegister";

const TYPES = ["individual", "business"] as const;

function TypeFields({ workflow }: { workflow: RegisterWorkflow }) {
  const { form, chooseType } = workflow;
  const { t } = useLanguage();
  const id = useId();
  return (
    <>
      <p id={id} className={styles.strong}>
        {t("register.type")}
      </p>
      <Radio.Group
        className={styles.stack ?? ""}
        aria-labelledby={id}
        value={form.legalType}
        onChange={(event) => chooseType(event.target.value as LegalType)}
      >
        {TYPES.map((type) => (
          <Radio
            key={type}
            value={type}
            className={`${styles.option} ${type === form.legalType ? styles.chosen : ""}`}
          >
            <span className={styles.words}>
              <span className={styles.strong}>{t(`register.type.${type}`)}</span>
              <span className={styles.quiet}>{t(`register.type.${type}.hint`)}</span>
            </span>
          </Radio>
        ))}
      </Radio.Group>
    </>
  );
}

interface TextField {
  name: SellerField;
  label: Parameters<ReturnType<typeof useLanguage>["t"]>[0];
  hint?: Parameters<ReturnType<typeof useLanguage>["t"]>[0];
  type?: string;
  /** These are the person's own details, which their phone already knows. */
  autoComplete: string;
  maxLength?: number;
  longest?: number;
}

const fields: Record<LegalType, readonly TextField[]> = {
  individual: [
    {
      name: "name",
      label: "register.name.individual",
      autoComplete: "name",
      longest: LONGEST.organisationName,
    },
    {
      name: "phone",
      label: "signIn.phone",
      hint: "register.phone.hint",
      type: "tel",
      autoComplete: "tel",
      maxLength: 32,
    },
    {
      name: "email",
      label: "recipients.email",
      type: "email",
      autoComplete: "email",
      maxLength: 254,
    },
    { name: "taxNumber", label: "register.taxNumber.optional", autoComplete: "off", maxLength: 30 },
  ],
  business: [
    {
      name: "name",
      label: "register.name.business",
      autoComplete: "organization",
      longest: LONGEST.organisationName,
    },
    { name: "taxNumber", label: "register.taxNumber", autoComplete: "off", maxLength: 30 },
    {
      name: "phone",
      label: "signIn.phone",
      hint: "register.phone.hint",
      type: "tel",
      autoComplete: "tel",
      maxLength: 32,
    },
    {
      name: "email",
      label: "recipients.email",
      type: "email",
      autoComplete: "email",
      maxLength: 254,
    },
    {
      name: "address",
      label: "book.address",
      hint: "register.address.hint",
      autoComplete: "street-address",
      longest: LONGEST.address,
    },
  ],
};

function DetailFields({ workflow }: { workflow: RegisterWorkflow }) {
  const { form, problems, isFixed, change } = workflow;
  const { t } = useLanguage();
  return fields[form.legalType].map(
    ({ name, label, hint, type = "text", autoComplete, maxLength, longest }) => {
      const problem = problems[name];
      return (
        <Field
          key={name}
          label={t(label)}
          hint={hint && t(hint)}
          problem={problem && t(problem)}
          {...(longest ? { limit: { value: form[name], longest } } : {})}
        >
          {(control) => (
            <Input
              {...control}
              type={type}
              name={name}
              autoComplete={autoComplete}
              maxLength={maxLength}
              disabled={isFixed}
              value={form[name]}
              onChange={(event) => change(name, event.target.value)}
            />
          )}
        </Field>
      );
    },
  );
}

function DocumentFields({ workflow }: { workflow: RegisterWorkflow }) {
  const { kinds, documents, isBusy } = workflow;
  const messages = useLanguage();
  const { t } = messages;
  return kinds.map((kind) => {
    const chosen = documents.chosen[kind];
    return (
      <DocumentUpload
        key={kind}
        label={t(`register.document.${kind}`)}
        hint={t("register.document.hint")}
        fileName={chosen?.file.name ?? null}
        preview={chosen?.preview ?? null}
        check={t("register.document.check")}
        status={chosen?.isSent ? <p>{t("register.document.sent")}</p> : null}
        problem={chosen?.trouble ? troubleWords(chosen.trouble, messages) : null}
        acceptsPdf
        isDisabled={isBusy || chosen?.isSent === true}
        onFile={(photo) => documents.choose(kind, photo)}
      />
    );
  });
}

export function RegisterView(
  props: RegisterWorkflow & { onLeave: () => void; privacyHref: string | null },
) {
  const { onLeave, privacyHref, ...workflow } = props;
  const { step, steps, position, form, online, problem, corrections, documents } = workflow;
  const { isLast, isComplete, isBusy, isRegistered, back, next } = workflow;
  const { t } = useLanguage();
  const page = useRef<HTMLFormElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const isFirst = useRef(true);
  useEffect(() => {
    if (isFirst.current) {
      isFirst.current = false;
      return;
    }
    const wrong = page.current?.querySelector<HTMLElement>('[aria-invalid="true"]');
    (wrong ?? heading.current)?.focus();
  }, [step, corrections]);

  const titles = {
    type: t("register.title"),
    details: t(`register.details.${form.legalType}`),
    documents: t("register.documents"),
  };
  const following = steps[position];
  const label =
    problem?.kind === "unknown"
      ? t("parcel.action.checkAgain")
      : documents.hasTrouble
        ? t("action.tryAgain")
        : following
          ? t(`register.nextTo.${following === "documents" ? "documents" : "details"}`)
          : t(step === "documents" ? "register.sendForReview" : "register.submit");
  return (
    <PublicPage
      banner={
        online ? null : (
          <Notice
            banner
            tone="attention"
            Icon={DisconnectOutlined}
            title={t("signIn.offline.title")}
            body={t("register.offline")}
          />
        )
      }
    >
      <StepHeader
        current={position}
        total={steps.length}
        title={titles[step]}
        headingRef={heading}
        back={
          back ? (
            <StepBack label={t("book.back")} onClick={back} />
          ) : isRegistered ? null : (
            <StepBack label={t("book.back")} onClick={onLeave} />
          )
        }
      />
      <form
        ref={page}
        noValidate
        method="post"
        className={styles.form}
        onSubmit={(event) => {
          event.preventDefault();
          next();
        }}
      >
        {problem?.kind === "staff" ? (
          <Notice
            tone="attention"
            Icon={StopOutlined}
            title={t("register.staff.title")}
            body={t("register.staff.body")}
          />
        ) : problem && problem.kind !== "field" ? (
          <WriteProblem problem={problem} />
        ) : null}
        {step === "type" ? <TypeFields workflow={workflow} /> : null}
        {step === "details" ? <DetailFields workflow={workflow} /> : null}
        {step === "documents" ? <DocumentFields workflow={workflow} /> : null}
        <Button
          type="primary"
          htmlType="submit"
          loading={isBusy}
          disabled={!isComplete || (isLast && !online)}
        >
          {label}
        </Button>
        {isLast && !online ? <OfflineNote>{t("register.offline.keep")}</OfflineNote> : null}
      </form>
      {privacyHref ? (
        // A page of its own, because leaving this one would lose what was typed.
        <a href={privacyHref} target="_blank" rel="noopener">
          {t("register.privacy")}
        </a>
      ) : null}
    </PublicPage>
  );
}
