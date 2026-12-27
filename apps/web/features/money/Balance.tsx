"use client";

import "../../lib/i18n/money";

import { CheckOutlined, StopOutlined, WalletOutlined } from "@ant-design/icons";
import type { TableProps } from "antd";
import { useMemo } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { Notice } from "../../components/Notice";
import { PagedView } from "../../components/PagedView";
import { RouteLink } from "../../components/RouteLink";
import { RowsTable } from "../../components/RowsTable";
import { StatusTag } from "../../components/StatusTag";
import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { formatMoney, type Money } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { PAY_FEE_PATH } from "../../lib/navigation/entries";
import { type Paged, usePaged } from "../../lib/usePaged";
import { useIsWide } from "../../theme/useIsWide";
import { entryRow, type EntryRow, without } from "./model";
import styles from "./Money.module.css";
import { MoneyTabs } from "./MoneyTabs";
import type { BalancePage, MoneyPort } from "./port";
import { TopUp, type TopUpProps } from "./TopUp";

export interface BalanceProps {
  port: Pick<MoneyPort, "balance">;
  online: boolean;
  onTopUp: (amount: Money) => void;
  onLoaded?: ((asOf: number) => void) | undefined;
  startsAsking?: TopUpProps["startsAsking"];
}

function Blocked({ blocked }: { blocked: NonNullable<BalancePage["blocked"]> }) {
  const { t } = useLanguage();
  const parts = [
    ...blocked.what.map((what) => ({ key: what, Icon: StopOutlined, state: "stopped" as const })),
    { key: "ON_THE_WAY" as const, Icon: CheckOutlined, state: "goesOn" as const },
  ];
  return (
    <div className={styles.blocked}>
      <h2 className={styles.lead}>{t("money.blocked.what")}</h2>
      <ul className={styles.plain}>
        {parts.map(({ key, Icon, state }) => (
          <li key={key} className={styles.blockedPart}>
            <Icon aria-hidden className={styles.icon ?? ""} />
            <span className={styles.words}>
              <span className={styles.strong}>{t(`money.blocked.${key}`)}</span>
              <span>{t(`money.blocked.${state}`)}</span>
            </span>
          </li>
        ))}
      </ul>
      <p>{t("money.blocked.needed", { amount: formatMoney(blocked.needed) })}</p>
    </div>
  );
}

function BalanceCard({ page, props }: { page: BalancePage; props: BalanceProps }) {
  const { t, plural } = useLanguage();
  const { balance, blocked, due, topUp } = page;
  const { online, onTopUp, startsAsking = null } = props;
  const isOwing = balance.minor < 0;
  return (
    <section className={styles.balance} aria-labelledby="fee-balance">
      <h2 id="fee-balance" className={styles.quiet}>
        {t(isOwing ? "money.owed" : "money.balance")}
      </h2>
      <p className={styles.amountLarge}>{formatMoney(without(balance))}</p>
      {isOwing ? <p>{t("money.owed.body")}</p> : null}
      {due ? <p>{plural("money.due", due.parcels, { amount: formatMoney(due.amount) })}</p> : null}
      {blocked ? <Blocked blocked={blocked} /> : null}
      <div className={styles.actions}>
        <TopUp
          rules={topUp}
          needed={blocked?.needed ?? null}
          online={online}
          onTopUp={onTopUp}
          startsAsking={startsAsking}
        />
        {due && online ? <ButtonLink href={PAY_FEE_PATH}>{t("pay.title")}</ButtonLink> : null}
      </div>
    </section>
  );
}

function Note({ row }: { row: EntryRow }) {
  const { t } = useLanguage();
  if (!row.note) return null;
  return (
    <span className={styles.words}>
      <span>{row.note}</span>
      {row.isUnsettled ? (
        <RouteLink className={styles.link} href={PAY_FEE_PATH}>
          {t("money.entry.open")}
        </RouteLink>
      ) : null}
    </span>
  );
}

function Entries({ rows }: { rows: readonly EntryRow[] }) {
  const { t } = useLanguage();
  const isWide = useIsWide();
  if (!isWide) {
    return (
      <ul className={styles.cards}>
        {rows.map((row) => (
          <li key={row.key} className={styles.card}>
            <div className={styles.line}>
              <span className={styles.strong}>{row.title}</span>
              <span className={styles.amount}>{row.amount}</span>
            </div>
            <div className={styles.line}>
              <span className={styles.quiet}>{`${row.when}, ${row.how}`}</span>
              {row.status ? <StatusTag domain="payment" code={row.status} /> : null}
            </div>
            <Note row={row} />
          </li>
        ))}
      </ul>
    );
  }
  const columns: NonNullable<TableProps<EntryRow>["columns"]> = [
    { key: "when", dataIndex: "when", title: t("money.column.when"), width: "18%" },
    { key: "title", dataIndex: "title", title: t("money.column.what"), width: "26%" },
    { key: "how", dataIndex: "how", title: t("money.column.how"), width: "15%" },
    {
      key: "amount",
      dataIndex: "amount",
      title: t("pay.fact.amount"),
      width: "14%",
      align: "end",
      className: styles.amount ?? "",
    },
    {
      key: "status",
      title: t("parcels.column.status"),
      render: (_, row) => (
        <span className={styles.words}>
          {row.status ? <StatusTag domain="payment" code={row.status} /> : null}
          <Note row={row} />
        </span>
      ),
    },
  ];
  return (
    <RowsTable<EntryRow>
      label={t("money.entries")}
      className={styles.table}
      columns={columns}
      rows={rows}
    />
  );
}

function Loaded({ list, props }: { list: Paged<BalancePage>; props: BalanceProps }) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const now = useNow();
  const page = list.state.kind === "ready" ? list.state.value : null;
  const moment = useMemo(() => ({ now, format }), [now, format]);
  const rows = useMemo(
    () => page?.entries.map((entry) => entryRow(entry, moment, messages)) ?? [],
    [page, moment, messages],
  );
  if (!page) return null;
  return (
    <>
      <BalanceCard page={page} props={props} />
      <h2 className={styles.lead}>{t("money.entries")}</h2>
      {rows.length > 0 ? <Entries rows={rows} /> : <p>{t("money.entries.none")}</p>}
    </>
  );
}

/** What a seller has with us for our own fees. Money of their buyers is never part of it. */
export function Balance(props: BalanceProps) {
  const { port, online, onLoaded } = props;
  const { t } = useLanguage();
  const isWide = useIsWide();
  const list = usePaged({ load: port.balance, online, onLoaded });
  const page = list.state.kind === "ready" ? list.state.value : null;
  return (
    <PagedView
      title={t("nav.money")}
      list={list}
      count={page?.entries.length ?? 0}
      isCards={!isWide}
      offline={t("money.offline")}
      words={{
        loading: t("money.loading"),
        errorTitle: t("money.error.title"),
        errorBody: t("money.error.body"),
        pages: t("money.pages"),
      }}
      controls={
        <>
          <MoneyTabs current="balance" />
          {page?.blocked ? (
            <Notice
              tone="attention"
              Icon={WalletOutlined}
              title={t("money.blocked.title")}
              body={t("money.blocked.body")}
            />
          ) : null}
        </>
      }
      nothing={null}
    >
      <Loaded list={list} props={props} />
    </PagedView>
  );
}
