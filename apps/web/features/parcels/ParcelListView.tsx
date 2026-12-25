"use client";

import { DisconnectOutlined, InboxOutlined, PlusOutlined, SearchOutlined } from "@ant-design/icons";
import { Button, type InputRef } from "antd";
import { type ReactNode, useRef, useState } from "react";

import { Announcement } from "../../components/Announcement";
import { AsOf } from "../../components/AsOf";
import { ButtonLink } from "../../components/ButtonLink";
import { FailureState } from "../../components/FailureState";
import { freshness } from "../../components/freshness";
import { Notice } from "../../components/Notice";
import { PageHeader } from "../../components/PageHeader";
import { Pager } from "../../components/Pager";
import { RowsTableLoading } from "../../components/RowsTable";
import { StateMessage } from "../../components/StateMessage";
import { useNow } from "../../lib/clock/ClockProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { useIsWide } from "../../theme/useIsWide";
import type { ParcelRow } from "./model";
import { ParcelCards, ParcelCardsLoading } from "./ParcelCards";
import { ParcelFilterBar } from "./ParcelFilterBar";
import styles from "./ParcelList.module.css";
import { ParcelTable } from "./ParcelTable";
import type { useParcelList } from "./useParcelList";

export type ParcelListViewProps = ReturnType<typeof useParcelList>;

function BookButton() {
  const { t } = useLanguage();
  return (
    <ButtonLink type="primary" icon={<PlusOutlined aria-hidden />} href={pages.book.path}>
      {t("parcels.book")}
    </ButtonLink>
  );
}

function Rows({ rows }: { rows: readonly ParcelRow[] }) {
  return useIsWide() ? <ParcelTable rows={rows} /> : <ParcelCards rows={rows} />;
}

export function ParcelListView(props: ParcelListViewProps) {
  const { state, rows, paging, noMatch, isFiltered } = props;
  const { t, plural } = useLanguage();
  const more = paging.next ? t("list.more") : "";
  const none = isFiltered || paging.page > 1 ? noMatch.title : t("parcels.empty.title");
  const found = rows.length > 0 ? `${plural("parcels.found", rows.length)}. ${more}` : none;
  return (
    <>
      <Announcement>
        {state.kind === "loading"
          ? t("parcels.loading")
          : state.kind === "ready"
            ? found.trim()
            : ""}
      </Announcement>
      <Content {...props} />
    </>
  );
}

function Content(props: ParcelListViewProps) {
  const { state, rows, unsentRows, reload, staleAfter, canBook, isFiltered, paging } = props;
  const { t } = useLanguage();
  const isWide = useIsWide();
  const now = useNow();
  const [isFilterOpen, setIsFilterOpen] = useState(props.startsFiltering);
  const searchBox = useRef<InputRef>(null);
  const clear = () => {
    props.clearFilters();
    searchBox.current?.focus();
  };
  const bookButton = canBook ? <BookButton /> : null;

  const filterBar = (
    <ParcelFilterBar
      filters={props.filters}
      filterCount={props.filterCount}
      canClear={isFiltered && !(state.kind === "ready" && rows.length === 0)}
      isDisabled={!props.online}
      isOpen={isFilterOpen}
      onOpen={setIsFilterOpen}
      onFilter={props.filter}
      onClear={props.clearFilters}
      searchBox={searchBox}
    />
  );
  const page = (detail: ReactNode, content: ReactNode) => (
    <>
      <PageHeader title={t("parcels.title")} detail={detail} action={bookButton} />
      {props.online ? null : (
        <p className={styles.offline}>
          <DisconnectOutlined aria-hidden />
          <span>{t("parcels.offline")}</span>
        </p>
      )}
      {filterBar}
      {content}
    </>
  );

  if (state.kind === "loading") {
    return page(
      <p>{t("parcels.loading")}</p>,
      isWide ? <RowsTableLoading /> : <ParcelCardsLoading />,
    );
  }
  if (state.kind === "failed") {
    return (
      <>
        {unsentRows.length > 0 ? (
          <>
            <PageHeader title={t("parcels.unsent.title")} action={bookButton} />
            <Rows rows={unsentRows} />
          </>
        ) : null}
        {isFiltered ? filterBar : null}
        <FailureState
          failure={state.failure}
          title={t("parcels.error.title")}
          body={t("parcels.error.body")}
          onRetry={reload}
        />
      </>
    );
  }
  const at = state.value.asOf;
  const isStale = freshness({ at, now, staleAfter }).kind === "stale";
  const asOf = <AsOf at={at} staleAfter={staleAfter} onRefresh={reload} />;

  if (rows.length === 0 && !isFiltered && paging.page === 1) {
    return (
      <StateMessage Icon={InboxOutlined} title={t("parcels.empty.title")} actions={bookButton}>
        <p>{t("parcels.empty.body")}</p>
        {asOf}
      </StateMessage>
    );
  }
  return page(
    isStale ? null : asOf,
    <>
      {isStale ? asOf : null}
      {state.isRefreshFailed ? (
        <Notice
          tone="attention"
          Icon={DisconnectOutlined}
          title={t("parcels.refreshFailed.title")}
          body={t("parcels.refreshFailed.body")}
          action={<Button onClick={reload}>{t("action.tryAgain")}</Button>}
        />
      ) : null}
      {rows.length > 0 ? (
        <Rows rows={rows} />
      ) : (
        <StateMessage
          isPart
          Icon={SearchOutlined}
          title={props.noMatch.title}
          actions={isFiltered ? <Button onClick={clear}>{t("parcels.filter.clear")}</Button> : null}
        >
          <p>{props.noMatch.body}</p>
        </StateMessage>
      )}
      <Pager label={t("parcels.pages")} {...paging} />
    </>,
  );
}
