"use client";

import { DisconnectOutlined, FileUnknownOutlined } from "@ant-design/icons";
import { Button, Skeleton } from "antd";
import type { ReactNode, Ref } from "react";

import { useNow } from "../../lib/clock/ClockProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { Announcement } from "../Announcement";
import { AsOf } from "../AsOf";
import { ButtonLink } from "../ButtonLink";
import { FailureState } from "../FailureState";
import { freshness } from "../freshness";
import { Notice } from "../Notice";
import { OfflineNote } from "../OfflineNote";
import { BackLink, PageHeader } from "../PageHeader";
import { StateMessage } from "../StateMessage";
import { SignedInAgain } from "./SignedInAgain";
import styles from "./Staff.module.css";
import type { RecordState } from "./useRecord";

const STALE_AFTER = 15 * 60_000;

export interface RecordHead {
  title: string;
  tag?: ReactNode;
  detail?: ReactNode;
}

export interface RecordPageProps<Value extends { asOf: number; version?: number }> {
  record: RecordState<Value>;
  /** The page this one was opened from. A page of the menu has none. */
  back?: { href: string; label: string };
  /** The kind of record, such as "This problem", for the pages that have no record to show. */
  name: string;
  head: (value: Value) => RecordHead;
  headingRef?: Ref<HTMLHeadingElement>;
  children: (value: Value) => ReactNode;
}

/** Every state one record can be in, so that each page only draws what the record says. */
export function RecordPage<Value extends { asOf: number; version?: number }>(
  props: RecordPageProps<Value>,
) {
  const { record, back, name, head, headingRef, children } = props;
  const { state, online, reload } = record;
  const { t } = useLanguage();
  const now = useNow();

  if (state.kind === "loading") {
    return (
      <>
        <Announcement>{t("staff.loading")}</Announcement>
        <PageHeader title={name} {...(back ? { back } : {})} detail={<p>{t("staff.loading")}</p>} />
        <div aria-hidden>
          <Skeleton active={false} title={false} paragraph={{ rows: 6 }} />
        </div>
      </>
    );
  }
  if (state.kind === "failed") {
    return state.failure.kind === "notFound" ? (
      <StateMessage
        Icon={FileUnknownOutlined}
        title={t("staff.notThere.title")}
        actions={
          back ? (
            <ButtonLink type="primary" href={back.href}>
              {back.label}
            </ButtonLink>
          ) : null
        }
      >
        <p>{t("staff.notThere.body")}</p>
      </StateMessage>
    ) : (
      <>
        {back ? <BackLink {...back} /> : null}
        <FailureState
          failure={state.failure}
          title={t("staff.error.title")}
          body={t("staff.error.body")}
          onRetry={reload}
        />
      </>
    );
  }
  const { value } = state;
  const { title, tag, detail } = head(value);
  const staleAfter = online ? STALE_AFTER : undefined;
  const isStale = freshness({ at: value.asOf, now, staleAfter }).kind === "stale";
  const asOf = <AsOf at={value.asOf} staleAfter={staleAfter} onRefresh={reload} subject="page" />;
  return (
    <>
      <Announcement>{""}</Announcement>
      <PageHeader
        title={title}
        {...(back ? { back } : {})}
        tag={tag}
        headingRef={headingRef}
        detail={
          <>
            {detail}
            {isStale ? null : asOf}
          </>
        }
      />
      {isStale ? asOf : null}
      {online ? null : <OfflineNote>{t("staff.offline")}</OfflineNote>}
      {state.isRefreshFailed ? (
        <Notice
          tone="attention"
          Icon={DisconnectOutlined}
          title={t("staff.refreshFailed.title")}
          body={t("staff.refreshFailed.body")}
          action={<Button onClick={reload}>{t("action.tryAgain")}</Button>}
        />
      ) : null}
      <SignedInAgain version={value.version ?? null} />
      <div className={styles.page}>{children(value)}</div>
    </>
  );
}
