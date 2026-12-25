"use client";

import { Skeleton } from "antd";
import { lazy, Suspense } from "react";

import type FullTable from "./FullTable";
import type { RowsTableProps } from "./FullTable";
import styles from "./RowsTable.module.css";

/** Only wide screens show tables, so a phone never downloads one. */
const LaterTable = lazy(() => import("./FullTable")) as unknown as typeof FullTable;
const PLACEHOLDERS = ["first", "second", "third", "fourth", "fifth"];

export function RowsTableLoading() {
  return (
    <div className={styles.loading} aria-hidden>
      {PLACEHOLDERS.map((key) => (
        <Skeleton key={key} active={false} title={false} paragraph={{ rows: 1, width: "90%" }} />
      ))}
    </div>
  );
}

export function RowsTable<Row extends { key: string }>(props: RowsTableProps<Row>) {
  return (
    <Suspense fallback={<RowsTableLoading />}>
      <LaterTable<Row> {...props} />
    </Suspense>
  );
}
