"use client";

import { Skeleton, Table, type TableProps } from "antd";

import { RouteLink } from "../../components/RouteLink";
import { StatusTag } from "../../components/StatusTag";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { ParcelRow } from "./model";
import styles from "./ParcelList.module.css";

function CodeCell({ row }: { row: ParcelRow }) {
  const { t } = useLanguage();
  if (row.code !== null) {
    return (
      <RouteLink className={styles.cellLink} href={row.href}>
        {row.code}
      </RouteLink>
    );
  }
  return (
    <>
      <RouteLink
        className={styles.cellLink}
        href={row.href}
        aria-label={t("parcels.openBookingFor", { name: row.recipient })}
      >
        {t("parcels.openBooking")}
      </RouteLink>
      <span className={styles.under}>{t("parcels.noCode")}</span>
    </>
  );
}

function StatusCell({ row }: { row: ParcelRow }) {
  const under = row.savedAt ?? row.note;
  return (
    <>
      <StatusTag {...row.status} />
      {under ? <span className={styles.under}>{under}</span> : null}
    </>
  );
}

export function ParcelTable({ rows }: { rows: readonly ParcelRow[] }) {
  const { t } = useLanguage();
  const columns: TableProps<ParcelRow>["columns"] = [
    {
      key: "code",
      title: t("parcels.column.code"),
      width: "21%",
      render: (_, row) => <CodeCell row={row} />,
    },
    {
      key: "recipient",
      dataIndex: "recipient",
      title: t("parcels.column.recipient"),
      width: "20%",
    },
    {
      key: "destination",
      dataIndex: "destination",
      title: t("parcels.column.destination"),
      width: "25%",
    },
    {
      key: "status",
      title: t("parcels.column.status"),
      width: "23%",
      render: (_, row) => <StatusCell row={row} />,
    },
    {
      key: "fee",
      dataIndex: "fee",
      title: t("parcels.column.fee"),
      width: "11%",
      align: "end",
      className: styles.fee ?? "",
    },
  ];
  return (
    <Table<ParcelRow>
      className={styles.table ?? ""}
      aria-label={t("parcels.title")}
      columns={columns}
      dataSource={rows}
      rowKey="key"
      pagination={false}
    />
  );
}

const PLACEHOLDERS = ["first", "second", "third", "fourth", "fifth"];

export function ParcelTableLoading() {
  return (
    <div className={styles.tableLoading} aria-hidden>
      {PLACEHOLDERS.map((key) => (
        <Skeleton key={key} active={false} title={false} paragraph={{ rows: 1, width: "90%" }} />
      ))}
    </div>
  );
}
