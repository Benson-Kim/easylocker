"use client";

import { type ReactNode, useMemo } from "react";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { Paged, PageOf } from "../../lib/usePaged";
import { useIsWide } from "../../theme/useIsWide";
import { type NothingToList, PagedView } from "../PagedView";
import { RouteLink } from "../RouteLink";
import { RowsTable } from "../RowsTable";
import styles from "./Staff.module.css";

export interface StaffRow {
  key: string;
  href: string;
  title: string;
}

export interface StaffColumn<Row> {
  key: string;
  title: string;
  width?: string;
  /** Says itself, such as a status, so a card shows it without its name. */
  isPlain?: boolean;
  cell: (row: Row) => ReactNode;
}

export interface StaffListProps<Row extends StaffRow, Page extends PageOf> {
  title: string;
  /** The name of the first column, which holds the link. */
  first: string;
  intro?: string;
  list: Paged<Page>;
  rows: readonly Row[];
  columns: readonly StaffColumn<Row>[];
  controls?: ReactNode;
  action?: ReactNode;
  nothing: NothingToList;
}

/** A list as a table on a wide screen and as cards on a phone, with the same words in both. */
export function StaffList<Row extends StaffRow, Page extends PageOf>(
  props: StaffListProps<Row, Page>,
) {
  const { title, first, intro, list, rows, columns, controls, action, nothing } = props;
  const { t } = useLanguage();
  const isWide = useIsWide();
  const table = useMemo(
    () => [
      {
        key: "title",
        title: first,
        render: (_: unknown, row: Row) => (
          <RouteLink href={row.href} className={styles.link}>
            {row.title}
          </RouteLink>
        ),
      },
      ...columns.map(({ key, title: name, width, cell }) => ({
        key,
        title: name,
        ...(width ? { width } : {}),
        render: (_: unknown, row: Row) => cell(row),
      })),
    ],
    [first, columns],
  );
  return (
    <PagedView
      title={title}
      action={action}
      list={list}
      count={rows.length}
      isCards={!isWide}
      offline={t("staff.offline")}
      words={{
        loading: t("staff.loading"),
        errorTitle: t("staff.error.title"),
        errorBody: t("staff.error.body"),
        pages: t("staff.list.pages"),
      }}
      controls={
        <>
          {intro ? <p className={styles.quiet}>{intro}</p> : null}
          {controls}
        </>
      }
      nothing={rows.length > 0 ? null : { ...nothing, isPart: true }}
    >
      {isWide ? (
        <RowsTable<Row> label={title} className={undefined} columns={table} rows={rows} />
      ) : (
        <ul className={styles.cards}>
          {rows.map((row) => (
            <li key={row.key} className={styles.card}>
              <RouteLink href={row.href} className={`${styles.link} ${styles.strong}`}>
                {row.title}
              </RouteLink>
              {columns.map(({ key, title: name, isPlain, cell }) => (
                <span key={key}>
                  {isPlain ? null : <span className={styles.quiet}>{name}: </span>}
                  {cell(row)}
                </span>
              ))}
            </li>
          ))}
        </ul>
      )}
    </PagedView>
  );
}
