"use client";

import "../../lib/i18n/admin";

import {
  CheckCircleFilled,
  DisconnectOutlined,
  EditOutlined,
  FileSearchOutlined,
  StopFilled,
} from "@ant-design/icons";
import { Button, Skeleton } from "antd";
import { lazy, type ReactNode, Suspense } from "react";

import { AsOf } from "../../components/AsOf";
import { ButtonLink } from "../../components/ButtonLink";
import { CallSupport } from "../../components/CallSupport";
import { DetailList } from "../../components/DetailList";
import { FailureState } from "../../components/FailureState";
import { FocusOnShow } from "../../components/FocusOnShow";
import { Notice } from "../../components/Notice";
import { OfflineNote } from "../../components/OfflineNote";
import { PageHeader } from "../../components/PageHeader";
import { Section } from "../../components/Section";
import { StatusTag } from "../../components/StatusTag";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { EDIT_ORGANISATION_PATH } from "../../lib/navigation/entries";
import styles from "./Organisation.module.css";
import type { OrganisationWorkflow } from "./useOrganisation";

/** Loaded only when the server tells about documents. */
const Documents = lazy(() => import("./OrganisationDocuments"));

function Loading() {
  const { t } = useLanguage();
  return (
    <>
      <PageHeader
        title={t("nav.organisation")}
        detail={<p role="status">{t("organisation.loading")}</p>}
      />
      <div aria-hidden>
        <Skeleton active={false} paragraph={{ rows: 6 }} />
      </div>
    </>
  );
}

function Edit({ online, isMain }: { online: boolean; isMain: boolean }) {
  const { t } = useLanguage();
  const look = {
    icon: <EditOutlined aria-hidden />,
    ...(isMain ? { type: "primary" as const } : {}),
  };
  const words = t("organisation.edit");
  return online ? (
    <ButtonLink {...look} href={EDIT_ORGANISATION_PATH}>
      {words}
    </ButtonLink>
  ) : (
    <Button {...look} disabled>
      {words}
    </Button>
  );
}

export function OrganisationView(props: OrganisationWorkflow & { till: ReactNode }) {
  const { state, screen, reload, online, staleAfter, till, isJustSaved } = props;
  const { t } = useLanguage();
  if (state.kind === "failed") {
    return (
      <FailureState
        failure={state.failure}
        title={t("organisation.error.title")}
        body={t("organisation.error.body")}
        onRetry={reload}
      />
    );
  }
  if (state.kind === "loading" || !screen) return <Loading />;
  const { name, asOf, documents } = state.value;
  const { standing, notice, canEdit } = screen;
  return (
    <>
      <PageHeader
        title={name}
        tag={<StatusTag domain="organisation" code={standing} />}
        detail={<AsOf at={asOf} staleAfter={staleAfter} onRefresh={reload} subject="page" />}
        action={canEdit ? <Edit online={online} isMain={standing !== "suspended"} /> : null}
      />
      {isJustSaved ? (
        <FocusOnShow>
          <Notice
            tone="done"
            Icon={CheckCircleFilled}
            title={t("organisation.saved.title")}
            body={t("organisation.saved.body")}
          />
        </FocusOnShow>
      ) : null}
      {state.isRefreshFailed ? (
        <Notice
          tone="attention"
          Icon={DisconnectOutlined}
          title={t("home.refreshFailed.title")}
          body={t("parcels.refreshFailed.body")}
          action={<Button onClick={reload}>{t("action.tryAgain")}</Button>}
        />
      ) : null}
      {online ? null : <OfflineNote>{t("organisation.offline")}</OfflineNote>}
      {notice ? (
        <Notice {...notice} Icon={standing === "pending" ? FileSearchOutlined : StopFilled} />
      ) : (
        <p>{t("organisation.standing.active")}</p>
      )}
      {standing === "suspended" || standing === "closed" ? (
        <div>
          <CallSupport />
        </div>
      ) : null}
      <div className={styles.columns}>
        <div className={styles.main}>
          <Section title={t("organisation.legal")}>
            <DetailList items={screen.legal} />
            <p className={styles.quiet}>{t("organisation.legal.change")}</p>
          </Section>
          {documents ? (
            <Suspense fallback={null}>
              <Documents
                documents={documents}
                organisationId={props.organisationId}
                online={online}
                sendDocument={props.sendDocument}
                onSent={reload}
              />
            </Suspense>
          ) : null}
        </div>
        <div className={styles.column}>
          <Section title={t("organisation.contact")}>
            <DetailList items={screen.contact} />
          </Section>
          {till}
        </div>
      </div>
    </>
  );
}
