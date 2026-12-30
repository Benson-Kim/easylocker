"use client";

import {
  CheckCircleFilled,
  DisconnectOutlined,
  EditOutlined,
  PaperClipOutlined,
} from "@ant-design/icons";
import { Button, Input, Skeleton } from "antd";

import { AsOf } from "../../components/AsOf";
import { ButtonLink } from "../../components/ButtonLink";
import { DetailList } from "../../components/DetailList";
import { FailureState } from "../../components/FailureState";
import { Field } from "../../components/Field";
import { Notice } from "../../components/Notice";
import { OfflineNote } from "../../components/OfflineNote";
import { BackLink, PageHeader } from "../../components/PageHeader";
import { Reference } from "../../components/Reference";
import { Section } from "../../components/Section";
import { StatusTag } from "../../components/StatusTag";
import { WriteProblem } from "../../components/WriteProblem";
import { formatTrackingNumber } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import styles from "./Cases.module.css";
import type { EntryRow } from "./model";
import { PhotoPicker } from "./PhotoPicker";
import { type CaseOptions, type CaseWorkflow, useCase } from "./useCase";

export function Case(options: CaseOptions) {
  return <CaseView {...useCase(options)} />;
}

function Entries({ entries }: { entries: readonly EntryRow[] }) {
  const { t } = useLanguage();
  return (
    <section className={styles.stack} aria-label={t("cases.said")}>
      <h2 className={styles.heading}>{t("cases.said")}</h2>
      <ol className={styles.cards}>
        {entries.map(({ key, who, when, message, photos }) => (
          <li key={key} className={styles.card}>
            <div className={styles.entryHead}>
              <span className={styles.strong}>{who}</span>
              <span className={styles.quiet}>{when}</span>
            </div>
            <p className={styles.message}>{message}</p>
            {photos.map((name) => (
              <p key={name} className={styles.file}>
                <PaperClipOutlined aria-hidden />
                <span>{name}</span>
              </p>
            ))}
          </li>
        ))}
      </ol>
    </section>
  );
}

function AddEntry({ form, online }: Pick<CaseWorkflow, "form" | "online">) {
  const { message, photos, isEmpty, isBusy, isChanged, isAdded, trouble } = form;
  const { t } = useLanguage();
  return (
    <Section title={t("cases.add")}>
      <form
        noValidate
        className={styles.form}
        onSubmit={(event) => {
          event.preventDefault();
          form.send();
        }}
      >
        {trouble && !isChanged ? <WriteProblem problem={trouble} /> : null}
        <Field label={t("cases.message")} problem={isEmpty ? t("cases.problem.entry") : null}>
          {(control) => (
            <Input.TextArea
              {...control}
              rows={3}
              maxLength={2000}
              disabled={isBusy}
              value={message}
              onChange={(event) => form.write(event.target.value)}
            />
          )}
        </Field>
        <PhotoPicker photos={photos} isDisabled={isBusy} onChange={form.setPhotos} />
        <Button type="primary" htmlType="submit" loading={isBusy} disabled={!online}>
          {t(
            isChanged
              ? "cases.sendAnyway"
              : trouble?.kind === "unknown"
                ? "parcel.action.checkAgain"
                : "cases.sendEntry",
          )}
        </Button>
        <p role="status">{isAdded ? t("cases.added") : null}</p>
        {isChanged ? <Button onClick={form.discard}>{t("cases.discard")}</Button> : null}
        {online ? null : <OfflineNote>{t("cases.offline")}</OfflineNote>}
      </form>
    </Section>
  );
}

function CaseView(workflow: CaseWorkflow) {
  const { state, reload, online, staleAfter, entries, isFinished, form } = workflow;
  const { t } = useLanguage();
  const back = { href: pages.cases.path, label: t("nav.problems") };
  if (state.kind === "failed") {
    const isMissing = state.failure.kind === "notFound";
    return (
      <>
        <BackLink {...back} />
        <FailureState
          failure={state.failure}
          title={t(isMissing ? "cases.missing.title" : "cases.error.title")}
          body={t(isMissing ? "cases.missing.body" : "recipients.error.body")}
          onRetry={reload}
        />
      </>
    );
  }
  if (state.kind === "loading") {
    return (
      <>
        <PageHeader
          back={back}
          title={t("cases.single")}
          detail={<p role="status">{t("cases.loadingOne")}</p>}
        />
        <div aria-hidden>
          <Skeleton active={false} paragraph={{ rows: 6 }} />
        </div>
      </>
    );
  }
  const { kind, status, parcel, reference, openedAt, asOf, canAdd } = state.value;
  return (
    <>
      <PageHeader
        back={back}
        title={t(`cases.kind.${kind}`)}
        tag={<StatusTag domain="case" code={status} />}
        detail={<AsOf at={asOf} staleAfter={staleAfter} onRefresh={reload} subject="page" />}
      />
      {state.isRefreshFailed || !online ? (
        <Notice
          tone="attention"
          Icon={DisconnectOutlined}
          title={t("cases.old.title")}
          body={t("parcels.refreshFailed.body")}
        />
      ) : null}
      {isFinished ? (
        <Notice
          tone="done"
          Icon={CheckCircleFilled}
          title={t("cases.finished.title")}
          body={t("cases.finished.body")}
        />
      ) : null}
      {form.isChanged ? (
        <Notice
          tone="attention"
          Icon={EditOutlined}
          title={t("cases.clash.title")}
          body={t("cases.clash.body")}
        />
      ) : null}
      <div className={styles.columns}>
        <div className={styles.main}>
          <Entries entries={entries} />
          {canAdd && !isFinished ? <AddEntry form={form} online={online} /> : null}
        </div>
        <div className={styles.aside}>
          <Reference code={reference} at={openedAt} />
          <Section title={t("parcel.parcel")}>
            <DetailList
              items={[
                {
                  label: t("parcels.column.code"),
                  value: formatTrackingNumber(parcel.trackingNumber),
                },
                { label: t("book.to"), value: parcel.recipientName },
                { label: t("parcels.column.destination"), value: parcel.destination },
              ]}
            />
            <div>
              <StatusTag domain="parcel" code={parcel.status} />
            </div>
            <ButtonLink href={`${pages.parcels.path}/${encodeURIComponent(parcel.id)}`}>
              {t("book.done.open")}
            </ButtonLink>
          </Section>
        </div>
      </div>
    </>
  );
}
