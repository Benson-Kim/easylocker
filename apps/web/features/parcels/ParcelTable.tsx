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
  const under = row.note;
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
      width: "20%",
      render: (_, row) => <CodeCell row={row} />,
    },
    {
      key: "recipient",
      dataIndex: "recipient",
      title: t("parcels.column.recipient"),
      width: "15%",
    },
    {
      key: "destination",
      dataIndex: "destination",
      title: t("parcels.column.destination"),
      width: "19%",
    },
    {
      key: "status",
      title: t("parcels.column.status"),
      width: "18%",
      render: (_, row) => <StatusCell row={row} />,
    },
    {
      key: "payOnDelivery",
      title: t("parcels.column.payOnDelivery"),
      width: "13%",
      className: styles.amount ?? "",
      render: (_, row) => row.payOnDelivery || t("parcels.paysNothing"),
    },
    {
      key: "date",
      dataIndex: "date",
      title: t("parcels.column.date"),
      width: "15%",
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
