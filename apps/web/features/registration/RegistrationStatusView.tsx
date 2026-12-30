"use client";

import {
  CheckCircleFilled,
  DisconnectOutlined,
  ExclamationCircleOutlined,
  FileSearchOutlined,
  StopOutlined,
} from "@ant-design/icons";
import { Button } from "antd";
import { type ComponentType, useEffect, useRef } from "react";

import { AsOf } from "../../components/AsOf";
import { ButtonLink } from "../../components/ButtonLink";
import { CallSupport } from "../../components/CallSupport";
import { DetailList } from "../../components/DetailList";
import { DocumentUpload } from "../../components/DocumentUpload";
import { FailureState } from "../../components/FailureState";
import { moveTo } from "../../components/moveTo";
import { Notice } from "../../components/Notice";
import { OfflineNote } from "../../components/OfflineNote";
import { PageHeader } from "../../components/PageHeader";
import { Section } from "../../components/Section";
import { StatusTag } from "../../components/StatusTag";
import { formatPhone } from "../../lib/format/phone";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { type Standing, standingOf } from "./model";
import type { Registration, SentDocument } from "./port";
import styles from "./Registration.module.css";
import { troubleWords } from "./troubleWords";
import type { RegistrationStatusWorkflow } from "./useRegistrationStatus";

const looks: Record<
  Standing,
  {
    Icon: ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
    tone: "moving" | "attention" | "done" | "failed";
  }
> = {
  waiting: { Icon: FileSearchOutlined, tone: "moving" },
  documentRejected: { Icon: ExclamationCircleOutlined, tone: "attention" },
  approved: { Icon: CheckCircleFilled, tone: "done" },
  suspended: { Icon: StopOutlined, tone: "attention" },
  closed: { Icon: StopOutlined, tone: "failed" },
};

interface RejectedProps {
  documents: readonly SentDocument[];
  workflow: RegistrationStatusWorkflow;
}

function Rejected({ documents, workflow }: RejectedProps) {
  const { online, sendAgain } = workflow;
  const { chosen, choose, isSending, canSend } = workflow.documents;
  const messages = useLanguage();
  const { t } = messages;
  const rejected = documents.filter(({ review }) => review === "REJECTED");
  const isReady = rejected.every(({ kind }) => chosen[kind]);
  if (!canSend) return null;
  return (
    <>
      {rejected.map(({ kind, reason }) => {
        const file = chosen[kind];
        const trouble = file?.trouble ? troubleWords(file.trouble, messages) : null;
        return (
          <DocumentUpload
            key={kind}
            label={t(`register.document.${kind}`)}
            hint={t("register.document.hint")}
            fileName={file?.file.name ?? null}
            preview={file?.preview ?? null}
            check={t("register.document.check")}
            status={<StatusTag domain="document" code={file ? "WAITING" : "REJECTED"} />}
            problem={file ? trouble : (reason ?? t("status.document.REJECTED.meaning"))}
            acceptsPdf
            isDisabled={isSending}
            onFile={(photo) => choose(kind, photo)}
          />
        );
      })}
      <Button type="primary" loading={isSending} disabled={!isReady || !online} onClick={sendAgain}>
        {t("register.sendAgain")}
      </Button>
      {isReady ? null : <p className={styles.quiet}>{t("register.chooseFirst")}</p>}
    </>
  );
}

function Sent({ registration }: { registration: Registration }) {
  const { t } = useLanguage();
  const { name, phone, legalType, documents } = registration;
  return (
    <Section title={t("register.sent")}>
      <DetailList
        items={[
          { label: t(`register.name.${legalType}`), value: name },
          { label: t("signIn.phone"), value: formatPhone(phone) },
          ...(documents ?? []).map(({ kind, review }) => ({
            label: t(`register.document.${kind}`),
            value: <StatusTag domain="document" code={review} />,
          })),
        ]}
      />
    </Section>
  );
}

export function RegistrationStatusView(workflow: RegistrationStatusWorkflow) {
  const { state, reload, online, staleAfter } = workflow;
  const { t } = useLanguage();
  const standingBox = useRef<HTMLDivElement>(null);
  const now = state.kind === "ready" ? standingOf(state.value) : null;
  const before = useRef(now);
  useEffect(() => {
    // What was sent again has gone from the page, and with it the button that sent it.
    if (before.current === "documentRejected" && now !== "documentRejected") {
      moveTo(standingBox.current);
    }
    before.current = now;
  }, [now]);
  if (state.kind === "failed") {
    return (
      <FailureState
        failure={state.failure}
        title={t("register.error.title")}
        body={t("recipients.error.body")}
        onRetry={reload}
      />
    );
  }
  if (state.kind === "loading") {
    return (
      <PageHeader
        title={t("register.status.title")}
        detail={<p role="status">{t("register.status.loading")}</p>}
      />
    );
  }
  const registration = state.value;
  const standing = standingOf(registration);
  const { Icon, tone } = looks[standing];
  const { reason, documents } = registration;
  return (
    <div className={styles.page}>
      <PageHeader
        title={t("register.status.title")}
        detail={
          <AsOf at={registration.asOf} staleAfter={staleAfter} onRefresh={reload} subject="page" />
        }
      />
      {state.isRefreshFailed ? (
        <Notice
          tone="attention"
          Icon={DisconnectOutlined}
          title={t("home.refreshFailed.title")}
          body={t("parcels.refreshFailed.body")}
        />
      ) : null}
      {online ? null : <OfflineNote>{t("register.status.offline")}</OfflineNote>}
      <div ref={standingBox} tabIndex={-1} className={styles.standing}>
        <Notice
          tone={tone}
          Icon={Icon}
          title={t(`register.standing.${standing}.title`)}
          body={reason ?? t(`register.standing.${standing}.body`)}
        />
      </div>
      {standing === "documentRejected" && documents ? (
        <Rejected documents={documents} workflow={workflow} />
      ) : null}
      {standing === "suspended" || standing === "closed" ? <CallSupport /> : null}
      <Sent registration={registration} />
      {standing === "waiting" ? (
        <Section title={t("book.done.next")}>
          <ol className={styles.steps}>
            <li>{t("register.next.check")}</li>
            <li>{t("register.next.book")}</li>
          </ol>
        </Section>
      ) : null}
      <div className={styles.stack}>
        {standing === "approved" ? (
          <ButtonLink type="primary" href={pages.book.path}>
            {t("parcels.book")}
          </ButtonLink>
        ) : null}
        <ButtonLink href={pages.home.path}>{t("register.goHome")}</ButtonLink>
      </div>
    </div>
  );
}
