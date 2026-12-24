"use client";

import { InboxOutlined, PlusOutlined } from "@ant-design/icons";

import { AsOf } from "../../components/AsOf";
import { ButtonLink } from "../../components/ButtonLink";
import { ErrorState } from "../../components/ErrorState";
import { PageHeader } from "../../components/PageHeader";
import { StateMessage } from "../../components/StateMessage";
import { useNow } from "../../lib/clock/ClockProvider";
import { freshness } from "../../components/freshness";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { useIsWide } from "../../theme/useIsWide";
import { ParcelCards, ParcelCardsLoading } from "./ParcelCards";
import { ParcelTable, ParcelTableLoading } from "./ParcelTable";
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

export function ParcelListView({ state, rows, reload, staleAfter }: ParcelListViewProps) {
  const { t } = useLanguage();
  const isWide = useIsWide();
  const now = useNow();

  if (state.kind === "loading") {
    return (
      <>
        <PageHeader
          title={t("parcels.title")}
          detail={<p role="status">{t("parcels.loading")}</p>}
          action={<BookButton />}
        />
        {isWide ? <ParcelTableLoading /> : <ParcelCardsLoading />}
      </>
    );
  }
  if (state.kind === "failed") {
    return (
      <ErrorState
        title={t("parcels.error.title")}
        body={t("parcels.error.body")}
        reference={state.failure.reference}
        at={state.failure.at}
        onRetry={reload}
      />
    );
  }
  if (rows.length === 0) {
    return (
      <StateMessage Icon={InboxOutlined} title={t("parcels.empty.title")} actions={<BookButton />}>
        <p>{t("parcels.empty.body")}</p>
      </StateMessage>
    );
  }
  const at = state.value.asOf;
  const isStale = freshness({ at, now, staleAfter }).kind === "stale";
  const asOf = <AsOf at={at} staleAfter={staleAfter} onRefresh={reload} />;
  return (
    <>
      <PageHeader
        title={t("parcels.title")}
        detail={isStale ? null : asOf}
        action={<BookButton />}
      />
      {isStale ? asOf : null}
      {isWide ? <ParcelTable rows={rows} /> : <ParcelCards rows={rows} />}
    </>
  );
}
