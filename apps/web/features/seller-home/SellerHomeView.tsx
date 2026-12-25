"use client";

import {
  CheckCircleOutlined,
  CloudUploadOutlined,
  DisconnectOutlined,
  ExclamationCircleOutlined,
  InboxOutlined,
  PlusOutlined,
  ShopOutlined,
  TruckOutlined,
} from "@ant-design/icons";
import { Button, Skeleton } from "antd";
import type { ComponentType } from "react";

import { AsOf } from "../../components/AsOf";
import { ButtonLink } from "../../components/ButtonLink";
import { FailureState } from "../../components/FailureState";
import { freshness } from "../../components/freshness";
import { Notice } from "../../components/Notice";
import { OfflineNote } from "../../components/OfflineNote";
import { PageHeader } from "../../components/PageHeader";
import { RouteLink } from "../../components/RouteLink";
import { Section } from "../../components/Section";
import { StateMessage } from "../../components/StateMessage";
import { useNow } from "../../lib/clock/ClockProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { parcelViewHref } from "../../lib/navigation/parcelViews";
import { useIsWide } from "../../theme/useIsWide";
import { FirstTasks } from "./FirstTasks";
import type { CountTile, Group } from "./model";
import styles from "./SellerHome.module.css";
import type { SellerHomeWorkflow } from "./useSellerHome";

const icons: Record<Group, ComponentType<{ className?: string; "aria-hidden"?: boolean }>> = {
  attention: ExclamationCircleOutlined,
  transit: TruckOutlined,
  waiting: ShopOutlined,
  delivered: CheckCircleOutlined,
};

function BookButton() {
  const { t } = useLanguage();
  return (
    <ButtonLink type="primary" icon={<PlusOutlined aria-hidden />} href={pages.book.path}>
      {t("parcels.book")}
    </ButtonLink>
  );
}

function Tiles({ tiles }: { tiles: readonly CountTile[] }) {
  return (
    <ul className={styles.tiles}>
      {tiles.map(({ group, value, label, href, needsAttention }) => {
        const Icon = icons[group];
        return (
          <li key={group}>
            <RouteLink
              href={href}
              className={`${styles.tile} ${needsAttention ? styles.attention : ""}`}
            >
              {value === null ? null : <span className={styles.value}>{value}</span>}
              <span className={styles.label}>{label}</span>
              <Icon aria-hidden className={styles.icon ?? ""} />
            </RouteLink>
          </li>
        );
      })}
    </ul>
  );
}

function Drafts({ count }: { count: number }) {
  const { t, plural } = useLanguage();
  const device = useIsWide() ? "computer" : "phone";
  if (count === 0) return null;
  return (
    <Section title={t("nav.drafts")}>
      <p>{plural(`home.drafts.${device}`, count)}</p>
      <div>
        <ButtonLink icon={<CloudUploadOutlined aria-hidden />} href={pages.drafts.path}>
          {t("home.drafts.open")}
        </ButtonLink>
      </div>
    </Section>
  );
}

function Loading() {
  const { t } = useLanguage();
  return (
    <>
      <PageHeader title={t("nav.home")} detail={<p role="status">{t("home.loading")}</p>} />
      <div className={styles.tiles} aria-hidden>
        {Object.keys(icons).map((key) => (
          <div key={key} className={styles.tile}>
            <Skeleton active={false} title={{ width: "40%" }} paragraph={{ rows: 1 }} />
          </div>
        ))}
      </div>
    </>
  );
}

export function SellerHomeView(workflow: SellerHomeWorkflow) {
  const { state, screen, reload, online, drafts, staleAfter, canBook, isActive } = workflow;
  const { t } = useLanguage();
  const now = useNow();
  if (state.kind === "failed") {
    return (
      <>
        <FailureState
          failure={state.failure}
          title={t("home.error.title")}
          body={t("home.error.body")}
          onRetry={reload}
        />
        {canBook && isActive ? <BookButton /> : null}
        <Drafts count={drafts} />
      </>
    );
  }
  if (state.kind === "loading" || !screen) return <Loading />;
  const at = state.value.asOf;
  const isStale = freshness({ at, now, staleAfter }).kind === "stale";
  const asOf = <AsOf at={at} staleAfter={staleAfter} onRefresh={reload} subject="page" />;
  const refreshFailed = state.isRefreshFailed ? (
    <Notice
      tone="attention"
      Icon={DisconnectOutlined}
      title={t("home.refreshFailed.title")}
      body={t("parcels.refreshFailed.body")}
      action={<Button onClick={reload}>{t("action.tryAgain")}</Button>}
    />
  ) : null;

  if (screen.kind === "first") {
    return (
      <>
        <PageHeader
          title={t("home.first.title")}
          detail={
            <>
              <p className={styles.quietText}>{screen.progress}</p>
              {isStale ? null : asOf}
            </>
          }
        />
        {isStale ? asOf : null}
        {refreshFailed}
        <FirstTasks tasks={screen.tasks} />
        <Drafts count={drafts} />
      </>
    );
  }
  const book = screen.canBook ? <BookButton /> : null;
  if (screen.kind === "quiet") {
    return (
      <>
        <StateMessage
          Icon={InboxOutlined}
          title={t("home.quiet.title")}
          actions={
            <>
              {book}
              <ButtonLink href={pages.parcels.path}>{t("home.quiet.old")}</ButtonLink>
            </>
          }
        >
          <p>{t("home.quiet.body")}</p>
          {asOf}
        </StateMessage>
        <Drafts count={drafts} />
      </>
    );
  }
  return (
    <>
      <PageHeader title={t("nav.home")} detail={isStale ? null : asOf} action={book} />
      {isStale ? asOf : null}
      {refreshFailed}
      {online || state.value.counts === null ? null : (
        <OfflineNote>{t("home.offline")}</OfflineNote>
      )}
      <Tiles tiles={screen.tiles} />
      <div className={styles.sections}>
        {screen.claims ? (
          <Section title={t("home.payOnDelivery")}>
            <RouteLink href={parcelViewHref("attention")} className={styles.claims}>
              {screen.claims}
            </RouteLink>
          </Section>
        ) : null}
        {screen.feeBalance ? (
          <Section title={t("home.feeBalance")}>
            <p className={styles.value}>{screen.feeBalance}</p>
          </Section>
        ) : null}
        <Drafts count={drafts} />
      </div>
    </>
  );
}
