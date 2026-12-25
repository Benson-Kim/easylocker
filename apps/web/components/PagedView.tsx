"use client";

import { DisconnectOutlined } from "@ant-design/icons";
import { Button, Skeleton } from "antd";
import type { ComponentType, ReactNode } from "react";

import { useNow } from "../lib/clock/ClockProvider";
import { useLanguage } from "../lib/i18n/LanguageProvider";
import type { Paged, PageOf } from "../lib/usePaged";
import { AsOf } from "./AsOf";
import { FailureState } from "./FailureState";
import { freshness } from "./freshness";
import { Notice } from "./Notice";
import { OfflineNote } from "./OfflineNote";
import { PageHeader } from "./PageHeader";
import { Pager } from "./Pager";
import styles from "./PagedView.module.css";
import { RecordCardLoading } from "./RecordCard";
import { StateMessage } from "./StateMessage";

const MINUTE = 60_000;
const STALE_AFTER = 15 * MINUTE;
const PLACEHOLDERS = ["first", "second", "third"];

export interface NothingToList {
  Icon: ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
  title: string;
  body: string;
  action?: ReactNode;
  /** The search or the filter found nothing, so the page keeps its controls. */
  isPart?: boolean;
}

export interface PagedViewProps<Page extends PageOf> {
  title: string;
  action?: ReactNode;
  /** Search and filters. They stay on screen while the list loads. */
  controls?: ReactNode;
  list: Paged<Page>;
  words: { loading: string; errorTitle: string; errorBody: string; pages: string };
  /** Said while there is no network. */
  offline?: string;
  /** Set when the page that was loaded has nothing on it. */
  nothing: NothingToList | null;
  isCards?: boolean;
  children: ReactNode;
}

function Loading({ isCards }: { isCards: boolean }) {
  return (
    <div className={styles.loading} aria-hidden>
      {PLACEHOLDERS.map((key) =>
        isCards ? (
          <RecordCardLoading key={key} />
        ) : (
          <Skeleton key={key} active={false} title={false} paragraph={{ rows: 1, width: "90%" }} />
        ),
      )}
    </div>
  );
}

/** Every state a list from the server can be in, so that each list only draws its rows. */
export function PagedView<Page extends PageOf>(props: PagedViewProps<Page>) {
  const { title, action, controls, list, words, offline, nothing, isCards = true } = props;
  const { state, online, reload, paging } = list;
  const { t } = useLanguage();
  const now = useNow();
  const note = !online && offline ? <OfflineNote>{offline}</OfflineNote> : null;

  if (state.kind === "loading") {
    return (
      <>
        <PageHeader title={title} detail={<p role="status">{words.loading}</p>} action={action} />
        {controls}
        <Loading isCards={isCards} />
      </>
    );
  }
  if (state.kind === "failed") {
    const canBeAskedOtherwise = state.failure.kind === "refused";
    return (
      <>
        {canBeAskedOtherwise ? controls : null}
        <FailureState
          failure={state.failure}
          title={words.errorTitle}
          body={words.errorBody}
          onRetry={reload}
        />
      </>
    );
  }
  const at = state.value.asOf;
  const staleAfter = online ? STALE_AFTER : undefined;
  const isStale = freshness({ at, now, staleAfter }).kind === "stale";
  const asOf = <AsOf at={at} staleAfter={staleAfter} onRefresh={reload} subject="page" />;
  const message = nothing ? (
    <StateMessage
      Icon={nothing.Icon}
      title={nothing.title}
      actions={nothing.action}
      isPart={nothing.isPart ?? false}
    >
      <p>{nothing.body}</p>
      {nothing.isPart ? null : asOf}
    </StateMessage>
  ) : null;
  if (message && !nothing?.isPart && paging.page === 1) return message;
  return (
    <>
      <PageHeader title={title} detail={isStale ? null : asOf} action={action} />
      {isStale ? asOf : null}
      {note}
      {state.isRefreshFailed ? (
        <Notice
          tone="attention"
          Icon={DisconnectOutlined}
          title={t("parcels.refreshFailed.title")}
          body={t("parcels.refreshFailed.body")}
          action={<Button onClick={reload}>{t("action.tryAgain")}</Button>}
        />
      ) : null}
      {controls}
      {message ?? props.children}
      <Pager label={words.pages} {...paging} />
    </>
  );
}
