"use client";

import { DisconnectOutlined } from "@ant-design/icons";
import { Button, Skeleton } from "antd";
import type { ReactNode } from "react";

import { AsOf } from "../../components/AsOf";
import { DetailList } from "../../components/DetailList";
import { FailureState } from "../../components/FailureState";
import { Notice } from "../../components/Notice";
import { OfflineNote } from "../../components/OfflineNote";
import { PageHeader } from "../../components/PageHeader";
import { Section } from "../../components/Section";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Organisation.module.css";
import type { OrganisationWorkflow } from "./useOrganisation";

export function OrganisationView(props: OrganisationWorkflow & { till: ReactNode }) {
  const { state, screen, reload, online, staleAfter, till } = props;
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
  if (state.kind === "loading" || !screen) {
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
  const { name, asOf } = state.value;
  return (
    <>
      <PageHeader
        title={name}
        detail={<AsOf at={asOf} staleAfter={staleAfter} onRefresh={reload} subject="page" />}
      />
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
      <p>{screen.standing}</p>
      <div className={styles.columns}>
        <Section title={t("organisation.legal")}>
          <DetailList items={screen.legal} />
        </Section>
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
