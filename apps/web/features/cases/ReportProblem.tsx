"use client";

import { Button, Input, Radio } from "antd";
import { type ReactNode, useEffect, useId, useRef } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { Field } from "../../components/Field";
import { FreshActions } from "../../components/FreshActions";
import { OfflineNote } from "../../components/OfflineNote";
import { BackLink, PageHeader } from "../../components/PageHeader";
import { ProblemText } from "../../components/ProblemText";
import { Reference } from "../../components/Reference";
import { SearchBox } from "../../components/SearchBox";
import { Section } from "../../components/Section";
import { StatusTag } from "../../components/StatusTag";
import { StepBack, StepHeader } from "../../components/StepHeader";
import { useArrival } from "../../components/useArrival";
import { WriteProblem } from "../../components/WriteProblem";
import { formatTrackingNumber } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import styles from "./Cases.module.css";
import { caseHref, parcelWords } from "./model";
import { PhotoPicker } from "./PhotoPicker";
import { type CaseParcel, type CaseSummary, PROBLEM_KINDS, type ProblemKind } from "./port";
import { type ReportOptions, type ReportWorkflow, useReport } from "./useReport";

export function ReportProblem(options: ReportOptions) {
  return <ReportView {...useReport(options)} />;
}

const optionClass = (isChosen: boolean) =>
  `${styles.option} ${isChosen ? styles.chosen : ""}`.trim();

function Problem({ id, children }: { id: string; children: string }) {
  return <ProblemText id={id}>{children}</ProblemText>;
}

function ParcelStep({ workflow }: { workflow: ReportWorkflow }) {
  const { parcels, parcel, pick, typed, setTyped, find, isIncomplete, online } = workflow;
  const { t } = useLanguage();
  const id = useId();
  const problemId = useId();
  const { state } = parcels;
  return (
    <>
      <SearchBox
        label={t("cases.findParcel")}
        placeholder={t("parcels.search.placeholder")}
        value={typed}
        isDisabled={!online}
        onChange={setTyped}
        onFind={find}
      />
      <p id={id} className={styles.strong}>
        {t("cases.whichParcel")}
      </p>
      {isIncomplete ? <Problem id={problemId}>{t("cases.problem.parcel")}</Problem> : null}
      {state.kind === "loading" ? <p role="status">{t("parcels.loading")}</p> : null}
      {state.kind === "failed" ? (
        <div role="alert" className={styles.stack}>
          <p>{t("parcels.error.title")}</p>
          <div>
            <Button onClick={parcels.reload}>{t("action.tryAgain")}</Button>
          </div>
        </div>
      ) : null}
      {state.kind === "ready" && state.value.length === 0 ? (
        <p role="status">{t("parcels.noMatch.title")}</p>
      ) : null}
      {state.kind === "ready" ? (
        <Radio.Group
          className={styles.stack ?? ""}
          aria-labelledby={id}
          {...(isIncomplete ? { "aria-describedby": problemId } : {})}
          value={parcel?.id ?? null}
          onChange={(event) => {
            const chosen = state.value.find((one) => one.id === event.target.value);
            if (chosen) pick(chosen);
          }}
        >
          {state.value.map((one) => (
            <Radio
              key={one.id}
              value={one.id}
              className={optionClass(one.id === parcel?.id)}
              {...(isIncomplete ? { "aria-invalid": true } : {})}
            >
              <span className={styles.words}>
                <span className={styles.strong}>{one.recipientName}</span>
                <span className={styles.quiet}>{formatTrackingNumber(one.trackingNumber)}</span>
                <span className={styles.quiet}>{one.destination}</span>
              </span>
            </Radio>
          ))}
        </Radio.Group>
      ) : null}
    </>
  );
}

function KindStep({ workflow }: { workflow: ReportWorkflow }) {
  const { kind, chooseKind, isIncomplete } = workflow;
  const { t } = useLanguage();
  const id = useId();
  const problemId = useId();
  return (
    <>
      <p id={id} className={styles.strong}>
        {t("cases.whatWrong")}
      </p>
      {isIncomplete ? <Problem id={problemId}>{t("cases.problem.kind")}</Problem> : null}
      <Radio.Group
        className={styles.stack ?? ""}
        aria-labelledby={id}
        {...(isIncomplete ? { "aria-describedby": problemId } : {})}
        value={kind}
        onChange={(event) => chooseKind(event.target.value as ProblemKind)}
      >
        {PROBLEM_KINDS.map((one) => (
          <Radio
            key={one}
            value={one}
            className={optionClass(one === kind)}
            {...(isIncomplete ? { "aria-invalid": true } : {})}
          >
            <span className={styles.words}>
              <span className={styles.strong}>{t(`cases.kind.${one}`)}</span>
              <span className={styles.quiet}>{t(`cases.kind.${one}.hint`)}</span>
            </span>
          </Radio>
        ))}
      </Radio.Group>
    </>
  );
}

function DetailStep({ workflow }: { workflow: ReportWorkflow }) {
  const { message, write, photos, setPhotos, isIncomplete, isBusy } = workflow;
  const { t } = useLanguage();
  return (
    <>
      <Field
        label={t("cases.whatHappened")}
        hint={t("cases.whatHappened.hint")}
        problem={isIncomplete ? t("cases.problem.message") : null}
      >
        {(control) => (
          <Input.TextArea
            {...control}
            rows={4}
            maxLength={2000}
            disabled={isBusy}
            value={message}
            onChange={(event) => write(event.target.value)}
          />
        )}
      </Field>
      <PhotoPicker photos={photos} isDisabled={isBusy} onChange={setPhotos} />
    </>
  );
}

function ParcelCard({ parcel }: { parcel: CaseParcel }) {
  const messages = useLanguage();
  return (
    <div className={styles.card}>
      <p className={styles.strong}>{formatTrackingNumber(parcel.trackingNumber)}</p>
      <p>{parcelWords(parcel, messages)}</p>
      <div>
        <StatusTag domain="parcel" code={parcel.status} />
      </div>
    </div>
  );
}

function Sent({ report }: { report: CaseSummary }) {
  const { t } = useLanguage();
  const heading = useArrival();
  return (
    <div className={styles.page}>
      <PageHeader title={t("cases.sent.title")} headingRef={heading} />
      <Reference code={report.reference} at={report.changedAt} />
      <div>
        <StatusTag domain="case" code={report.status} />
      </div>
      <Section title={t("book.done.next")}>
        <ol className={styles.steps}>
          <li>{t("cases.next.pickUp")}</li>
          <li>{t("cases.next.answer")}</li>
        </ol>
      </Section>
      <FreshActions className={styles.stack}>
        <ButtonLink type="primary" href={caseHref(report.id)}>
          {t("cases.sent.open")}
        </ButtonLink>
        <ButtonLink href={pages.parcels.path}>{t("parcel.goToList")}</ButtonLink>
      </FreshActions>
    </div>
  );
}

function ReportView(workflow: ReportWorkflow) {
  const { step, position, total, parcel, kind, sent, online, isBusy, trouble, back } = workflow;
  const { isIncomplete, next } = workflow;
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
  }, [step, isIncomplete]);
  if (sent) return <Sent report={sent} />;

  const content: Record<typeof step, ReactNode> = {
    parcel: <ParcelStep workflow={workflow} />,
    kind: <KindStep workflow={workflow} />,
    details: <DetailStep workflow={workflow} />,
  };
  const title = step === "details" && kind ? t(`cases.kind.${kind}`) : t("parcel.actions.problem");
  const label =
    step !== "details"
      ? t(step === "parcel" ? "cases.nextTo.kind" : "cases.nextTo.details")
      : t(trouble?.kind === "unknown" ? "parcel.action.checkAgain" : "cases.send");
  return (
    <div className={styles.page}>
      <StepHeader
        current={position}
        total={total}
        title={title}
        headingRef={heading}
        back={
          back ? (
            <StepBack label={t("book.back")} onClick={back} />
          ) : (
            <BackLink href={pages.parcels.path} label={t("parcel.back")} />
          )
        }
      />
      {trouble ? <WriteProblem problem={trouble} /> : null}
      {step !== "parcel" && parcel ? <ParcelCard parcel={parcel} /> : null}
      {step === "parcel" ? content.parcel : null}
      <form
        ref={page}
        noValidate
        className={styles.form}
        onSubmit={(event) => {
          event.preventDefault();
          next();
        }}
      >
        {step === "parcel" ? null : content[step]}
        <Button
          type="primary"
          htmlType="submit"
          loading={isBusy}
          disabled={step === "details" && !online}
        >
          {label}
        </Button>
        {step === "details" && !online ? <OfflineNote>{t("cases.offline")}</OfflineNote> : null}
      </form>
    </div>
  );
}
