"use client";

import "../../lib/i18n/money";

import { DownloadOutlined, FileTextOutlined } from "@ant-design/icons";
import { Button, type TableProps } from "antd";
import { useCallback, useMemo, useState } from "react";

import { DetailList } from "../../components/DetailList";
import { PagedView } from "../../components/PagedView";
import { RouteLink } from "../../components/RouteLink";
import { RowsTable } from "../../components/RowsTable";
import { StatusTag } from "../../components/StatusTag";
import { WriteProblem } from "../../components/WriteProblem";
import { useMutation } from "../../lib/api/useMutation";
import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { saveFile } from "../../lib/saveFile";
import { usePaged } from "../../lib/usePaged";
import { useIsWide } from "../../theme/useIsWide";
import { type RefundRow, refundRow, type StatementRow, statementRow } from "./model";
import styles from "./Money.module.css";
import { MoneyTabs } from "./MoneyTabs";
import type { MoneyPort, StatementFile } from "./port";

export interface StatementsProps {
  port: Pick<MoneyPort, "statements" | "file">;
  online: boolean;
  onLoaded?: ((asOf: number) => void) | undefined;
}

interface Wanted {
  id: string;
  which: StatementFile;
}

function useFiles(port: StatementsProps["port"]) {
  const [wanted, setWanted] = useState<Wanted | null>(null);
  const fetching = useMutation(
    useCallback(({ id, which }: Wanted) => port.file(id, which), [port]),
    saveFile,
  );
  const failure = fetching.state.kind === "failed" ? fetching.state.failure : null;
  return {
    failure,
    isBusy: fetching.state.kind === "running",
    isFetching: ({ id, which }: Wanted) =>
      fetching.state.kind === "running" && wanted?.id === id && wanted.which === which,
    get: (one: Wanted) => {
      setWanted(one);
      void fetching.run(one);
    },
  };
}

type Files = ReturnType<typeof useFiles>;
interface RowProps {
  files: Files;
  online: boolean;
}

function Downloads({ row, files, online }: RowProps & { row: StatementRow }) {
  const { t } = useLanguage();
  const one = (which: StatementFile) => {
    const wanted = { id: row.key, which };
    return (
      <Button
        icon={<DownloadOutlined aria-hidden />}
        disabled={!online || (files.isBusy && !files.isFetching(wanted))}
        loading={files.isFetching(wanted)}
        aria-label={t(`money.download.${which}.named`, { month: row.title })}
        onClick={() => files.get(wanted)}
      >
        {t(`money.download.${which}`)}
      </Button>
    );
  };
  return (
    <div className={styles.rowActions}>
      {one("statement")}
      {row.canDownloadInvoice ? one("invoice") : null}
    </div>
  );
}

function StatementList({ rows, ...rest }: RowProps & { rows: readonly StatementRow[] }) {
  const { t } = useLanguage();
  const isWide = useIsWide();
  if (!isWide) {
    return (
      <ul className={styles.cards}>
        {rows.map((row) => (
          <li key={row.key} className={styles.card}>
            <h3 className={styles.strong}>{row.title}</h3>
            {row.note ? <p className={styles.quiet}>{row.note}</p> : null}
            <DetailList
              amounts
              items={[
                { label: t("nav.parcels"), value: row.parcels },
                { label: t("money.column.fees"), value: row.fees },
                { label: t("money.column.topUps"), value: row.topUps },
                { label: t("nav.refunds"), value: row.refunds },
              ]}
            />
            <p className={styles.words}>
              <span className={styles.quiet}>{t("money.column.invoice")}</span>
              <span>{row.invoice}</span>
            </p>
            <Downloads row={row} {...rest} />
          </li>
        ))}
      </ul>
    );
  }
  const amount = (key: "parcels" | "fees" | "topUps" | "refunds", title: string) => ({
    key,
    dataIndex: key,
    title,
    align: "end" as const,
    className: styles.number ?? "",
  });
  const columns: NonNullable<TableProps<StatementRow>["columns"]> = [
    {
      key: "title",
      title: t("money.column.month"),
      width: "20%",
      render: (_, row) => (
        <span className={styles.words}>
          <span className={styles.strong}>{row.title}</span>
          {row.note ? <span className={styles.quiet}>{row.note}</span> : null}
        </span>
      ),
    },
    amount("parcels", t("nav.parcels")),
    amount("fees", t("money.column.fees")),
    amount("topUps", t("money.column.topUps")),
    amount("refunds", t("nav.refunds")),
    { key: "invoice", dataIndex: "invoice", title: t("money.column.invoice"), width: "17%" },
    {
      key: "files",
      title: t("money.column.files"),
      width: "21%",
      render: (_, row) => <Downloads row={row} {...rest} />,
    },
  ];
  return (
    <RowsTable<StatementRow>
      label={t("nav.statements")}
      className={styles.table}
      columns={columns}
      rows={rows}
    />
  );
}

function RefundList({ rows }: { rows: readonly RefundRow[] }) {
  const { t } = useLanguage();
  if (rows.length === 0) return <p>{t("money.refunds.none")}</p>;
  return (
    <ul className={styles.cards}>
      {rows.map((row) => (
        <li key={row.key} className={styles.card}>
          <div className={styles.line}>
            <span className={styles.strong}>{row.title}</span>
            <span className={styles.amount}>{row.amount}</span>
          </div>
          <div className={styles.line}>
            <StatusTag domain="payment" code={row.status} />
            <span className={styles.quiet}>{row.when}</span>
          </div>
          <p>{row.note}</p>
        </li>
      ))}
    </ul>
  );
}

/** What each month came to, with its tax invoice, and what we gave back. */
export function Statements({ port, online, onLoaded }: StatementsProps) {
  const messages = useLanguage();
  const { t } = messages;
  const isWide = useIsWide();
  const format = useTimeFormat();
  const now = useNow();
  const list = usePaged({ load: port.statements, online, onLoaded });
  const files = useFiles(port);
  const page = list.state.kind === "ready" ? list.state.value : null;
  const rows = useMemo(
    () => page?.statements.map((one) => statementRow(one, page.asOf, format, messages)) ?? [],
    [page, format, messages],
  );
  const refunds = page?.refunds.map((one) => refundRow(one, { now, format }, messages)) ?? [];
  return (
    <PagedView
      title={t("nav.money")}
      list={list}
      count={rows.length}
      isCards={!isWide}
      offline={t("money.statements.offline")}
      words={{
        loading: t("money.statements.loading"),
        errorTitle: t("money.statements.error.title"),
        errorBody: t("money.statements.error.body"),
        pages: t("money.statements.pages"),
      }}
      controls={<MoneyTabs current="statements" />}
      nothing={
        rows.length === 0
          ? {
              Icon: FileTextOutlined,
              title: t("money.statements.none.title"),
              body: t("money.statements.none.body"),
              isPart: true,
            }
          : null
      }
    >
      <h2 className={styles.lead}>{t("nav.statements")}</h2>
      {files.failure ? (
        <WriteProblem
          problem={
            files.failure.isRefusal
              ? { kind: "notFetched", reference: files.failure.problem.reference }
              : { kind: "notFetched", reference: null }
          }
        />
      ) : null}
      <StatementList rows={rows} files={files} online={online} />
      <div className={styles.about}>
        <p>{t("money.invoice.about")}</p>
        <p>{t("money.invoice.yours")}</p>
        <RouteLink className={styles.link} href={pages.organisation.path}>
          {t("money.invoice.check")}
        </RouteLink>
      </div>
      {list.paging.page === 1 ? (
        <>
          <h2 className={styles.lead}>{t("nav.refunds")}</h2>
          <RefundList rows={refunds} />
        </>
      ) : null}
    </PagedView>
  );
}
