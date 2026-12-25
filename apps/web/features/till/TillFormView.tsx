"use client";

import {
  CheckCircleFilled,
  EditOutlined,
  ExclamationCircleFilled,
  LoginOutlined,
} from "@ant-design/icons";
import { Button, Input, Skeleton } from "antd";
import { useEffect, useRef } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { DetailList } from "../../components/DetailList";
import { FailureState } from "../../components/FailureState";
import { Field } from "../../components/Field";
import { moveTo } from "../../components/moveTo";
import { Notice } from "../../components/Notice";
import { OfflineNote } from "../../components/OfflineNote";
import { BackLink, PageHeader } from "../../components/PageHeader";
import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { useArrival } from "../../components/useArrival";
import { WriteProblem } from "../../components/WriteProblem";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { isForTheQuestion } from "./model";
import styles from "./Till.module.css";
import type { TillFormWorkflow } from "./useTillForm";

const FACTS = ["till.fact.booked", "till.fact.told", "till.fact.signIn"] as const;

function useBack() {
  const { t } = useLanguage();
  return { href: pages.organisation.path, label: t("nav.organisation") };
}

function Saved({ number, bookHref }: { number: string; bookHref: string | null }) {
  const { t } = useLanguage();
  const heading = useArrival();
  return (
    <div className={styles.page}>
      <PageHeader back={useBack()} headingRef={heading} title={t("till.saved.title")} />
      <Notice
        tone="done"
        Icon={CheckCircleFilled}
        title={t("till.saved.number", { number })}
        body={t("till.saved.body")}
      />
      <p>{t("till.unchecked")}</p>
      <div className={styles.actions}>
        <ButtonLink type="primary" href={pages.organisation.path}>
          {t("till.saved.organisation")}
        </ButtonLink>
        {bookHref ? <ButtonLink href={bookHref}>{t("till.saved.book")}</ButtonLink> : null}
      </div>
    </div>
  );
}

function News({ workflow }: { workflow: TillFormWorkflow }) {
  const { trouble, current, signInHref } = workflow;
  const { t } = useLanguage();
  const format = useTimeFormat();
  if (trouble?.kind === "signInAgain") {
    return (
      <Notice
        tone="attention"
        Icon={LoginOutlined}
        title={t("till.signIn.title")}
        body={t("till.signIn.body")}
        action={
          <ButtonLink type="primary" href={signInHref}>
            {t("till.signIn.open")}
          </ButtonLink>
        }
      />
    );
  }
  if (trouble?.kind !== "changed") return null;
  const when = current?.changedAt
    ? t("reference.at", {
        date: format.date(current.changedAt),
        time: format.time(current.changedAt),
      })
    : null;
  return (
    <Notice
      tone="attention"
      Icon={EditOutlined}
      title={t("till.changed.title")}
      body={
        current?.number && when
          ? t("till.changed.body", { number: current.number, when })
          : t("till.changed.unknown")
      }
    />
  );
}

interface QuestionProps {
  workflow: TillFormWorkflow;
  onClosed: () => void;
}

function Question({ workflow, onClosed }: QuestionProps) {
  const { isAsking, number, current, trouble, isBusy, goBack, confirm, organisationName } =
    workflow;
  const { t } = useLanguage();
  const back = useRef<HTMLButtonElement>(null);
  return (
    <ResponsiveDialog
      open={isAsking}
      title={t(current?.number ? "till.ask.change" : "till.ask.first", { number })}
      safeAction={back}
      onClose={goBack}
      onClosed={onClosed}
    >
      <DetailList
        items={[
          { label: t("nav.organisation"), value: organisationName },
          ...(current?.number ? [{ label: t("till.now"), value: current.number }] : []),
          { label: t("till.new"), value: number },
        ]}
      />
      <p>{t("till.ask.booked")}</p>
      <p>{t("till.ask.wrong")}</p>
      {isForTheQuestion(trouble) ? <WriteProblem problem={trouble} /> : null}
      <div className={styles.stack}>
        <Button type="primary" loading={isBusy} onClick={confirm}>
          {trouble?.kind === "unknown"
            ? t("parcel.action.checkAgain")
            : t("till.ask.yes", { number })}
        </Button>
        <Button ref={back} onClick={goBack}>
          {t("payOnDelivery.goBack")}
        </Button>
      </div>
    </ResponsiveDialog>
  );
}

function Form({ workflow }: { workflow: TillFormWorkflow }) {
  const { current, typed, problem, corrections, online, isBusy, trouble, type, ask } = workflow;
  const { t } = useLanguage();
  const page = useRef<HTMLFormElement>(null);
  const opener = useRef<HTMLButtonElement>(null);
  const news = useRef<HTMLDivElement>(null);
  const hasNews = trouble?.kind === "signInAgain" || trouble?.kind === "changed";
  const toField = () => page.current?.querySelector<HTMLElement>("[aria-invalid=true]");
  useEffect(() => {
    if (corrections > 0) toField()?.focus();
  }, [corrections]);
  return (
    <>
      {hasNews ? (
        <div ref={news} tabIndex={-1} className={styles.news}>
          <News workflow={workflow} />
        </div>
      ) : null}
      <Notice
        tone="attention"
        Icon={ExclamationCircleFilled}
        title={t("till.money.title")}
        body={t("till.money.body")}
      />
      {current?.number ? (
        <DetailList items={[{ label: t("till.now"), value: current.number }]} />
      ) : null}
      {online ? null : <OfflineNote>{t("till.offline")}</OfflineNote>}
      <form
        ref={page}
        noValidate
        autoComplete="off"
        className={styles.form}
        onSubmit={(event) => {
          event.preventDefault();
          ask();
        }}
      >
        <Field
          label={t(current?.number ? "till.field.new" : "till.field")}
          hint={t("till.field.hint")}
          problem={problem && t(problem)}
        >
          {(control) => (
            <Input
              {...control}
              inputMode="numeric"
              autoComplete="off"
              maxLength={20}
              disabled={isBusy}
              value={typed}
              onChange={(event) => type(event.target.value)}
            />
          )}
        </Field>
        <ul className={styles.facts}>
          {FACTS.map((fact) => (
            <li key={fact}>{t(fact)}</li>
          ))}
        </ul>
        <div className={styles.actions}>
          <Button ref={opener} type="primary" htmlType="submit" disabled={!online}>
            {t("till.save")}
          </Button>
          <ButtonLink href={pages.organisation.path}>{t("recipients.cancel")}</ButtonLink>
        </div>
      </form>
      <Question
        workflow={workflow}
        onClosed={() => {
          if (news.current) moveTo(news.current);
          else (toField() ?? opener.current)?.focus();
        }}
      />
    </>
  );
}

export function TillFormView(workflow: TillFormWorkflow) {
  const { state, reload, current, saved, organisationName, bookHref } = workflow;
  const { t } = useLanguage();
  const back = useBack();
  if (saved) return <Saved number={saved.number ?? ""} bookHref={bookHref} />;
  if (state.kind === "failed") {
    return (
      <>
        <BackLink {...back} />
        <FailureState
          failure={state.failure}
          title={t("till.error.title")}
          body={t("till.error.body")}
          onRetry={reload}
        />
      </>
    );
  }
  return (
    <div className={styles.page}>
      <PageHeader
        back={back}
        title={t(current?.number ? "till.change" : "home.task.till")}
        detail={<p className={styles.quiet}>{organisationName}</p>}
      />
      {current ? (
        <Form workflow={workflow} />
      ) : (
        <>
          <p role="status">{t("till.loading")}</p>
          <div aria-hidden>
            <Skeleton active={false} paragraph={{ rows: 4 }} />
          </div>
        </>
      )}
    </div>
  );
}
