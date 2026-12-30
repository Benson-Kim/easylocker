"use client";

import { CustomerServiceOutlined, FlagOutlined } from "@ant-design/icons";
import type { TableProps } from "antd";

import { ButtonLink } from "../../components/ButtonLink";
import { PagedView } from "../../components/PagedView";
import { RowsTable } from "../../components/RowsTable";
import { RecordCard } from "../../components/RecordCard";
import { RouteLink } from "../../components/RouteLink";
import { StatusTag } from "../../components/StatusTag";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useIsWide } from "../../theme/useIsWide";
import styles from "./Cases.module.css";
import type { CaseRow } from "./model";
import { type CaseListOptions, type CaseListWorkflow, useCaseList } from "./useCaseList";

export function CaseList(options: CaseListOptions) {
  return <CaseListView {...useCaseList(options)} />;
}

function Rows({ rows }: { rows: readonly CaseRow[] }) {
  const { t } = useLanguage();
  const isWide = useIsWide();
  if (!isWide) {
    return (
      <ul className={styles.cards}>
        {rows.map((row) => (
          <li key={row.key}>
            <RecordCard
              title={row.problem}
              lines={[
                t("cases.about", { code: row.parcel, name: row.recipient }),
                t("cases.changed", { when: row.changed }),
              ]}
              status={<StatusTag domain="case" code={row.status} />}
              detail={row.reference}
              href={row.href}
            />
          </li>
        ))}
      </ul>
    );
  }
  const columns: NonNullable<TableProps<CaseRow>["columns"]> = [
    {
      key: "reference",
      title: t("reference.label"),
      render: (_, row) => (
        <RouteLink className={styles.link} href={row.href}>
          {row.reference}
        </RouteLink>
      ),
    },
    { key: "problem", dataIndex: "problem", title: t("cases.column.problem") },
    {
      key: "parcel",
      title: t("parcel.title"),
      render: (_, row) => (
        <>
          {row.parcel}
          <span className={styles.under}>{row.recipient}</span>
        </>
      ),
    },
    {
      key: "status",
      title: t("parcels.column.status"),
      render: (_, row) => <StatusTag domain="case" code={row.status} />,
    },
    { key: "changed", dataIndex: "changed", title: t("cases.column.changed") },
  ];
  return (
    <RowsTable<CaseRow>
      label={t("nav.problems")}
      className={styles.table}
      columns={columns}
      rows={rows}
    />
  );
}

function CaseListView({ list, rows, reportHref }: CaseListWorkflow) {
  const { t } = useLanguage();
  const isWide = useIsWide();
  const report = (
    <ButtonLink type="primary" icon={<FlagOutlined aria-hidden />} href={reportHref}>
      {t("parcel.actions.problem")}
    </ButtonLink>
  );
  return (
    <PagedView
      title={t("nav.problems")}
      action={report}
      list={list}
      count={rows.length}
      isCards={!isWide}
      offline={t("returns.offline")}
      words={{
        loading: t("cases.loading"),
        errorTitle: t("cases.error.title"),
        errorBody: t("recipients.error.body"),
        pages: t("cases.pages"),
      }}
      nothing={
        rows.length > 0
          ? null
          : {
              Icon: CustomerServiceOutlined,
              title: t("cases.empty.title"),
              body: t("cases.empty.body"),
              action: report,
            }
      }
    >
      <Rows rows={rows} />
    </PagedView>
  );
}
