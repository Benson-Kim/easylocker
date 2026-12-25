"use client";

import { RollbackOutlined } from "@ant-design/icons";
import type { TableProps } from "antd";

import { ButtonLink } from "../../components/ButtonLink";
import { Choice } from "../../components/Choice";
import { PagedView } from "../../components/PagedView";
import { RowsTable } from "../../components/RowsTable";
import { RecordCard } from "../../components/RecordCard";
import { RouteLink } from "../../components/RouteLink";
import { StatusTag } from "../../components/StatusTag";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { useIsWide } from "../../theme/useIsWide";
import type { ReturnRow } from "./model";
import styles from "./Returns.module.css";
import type { ReturnsWorkflow } from "./useReturns";

const VIEWS = ["coming", "returned", "all"] as const;

function Rows({ rows }: { rows: readonly ReturnRow[] }) {
  const { t } = useLanguage();
  const isWide = useIsWide();
  if (!isWide) {
    return (
      <ul className={styles.cards}>
        {rows.map((row) => (
          <li key={row.key}>
            <RecordCard
              title={row.recipient}
              lines={[
                row.why && t("returns.why", { reason: row.why }),
                row.place && t("returns.now", { place: row.place }),
              ].filter((line) => line !== "")}
              status={<StatusTag domain="parcel" code={row.status} />}
              detail={row.code}
              note={t("returns.toDo", { what: row.toDo })}
              href={row.href}
            />
          </li>
        ))}
      </ul>
    );
  }
  const columns: NonNullable<TableProps<ReturnRow>["columns"]> = [
    {
      key: "code",
      title: t("parcels.column.code"),
      render: (_, row) => (
        <RouteLink className={styles.link} href={row.href}>
          {row.code}
        </RouteLink>
      ),
    },
    { key: "recipient", dataIndex: "recipient", title: t("parcels.column.recipient") },
    {
      key: "status",
      title: t("parcels.column.status"),
      render: (_, row) => <StatusTag domain="parcel" code={row.status} />,
    },
    ...(rows.some(({ why }) => why)
      ? [{ key: "why", dataIndex: "why", title: t("returns.column.why") }]
      : []),
    ...(rows.some(({ place }) => place)
      ? [{ key: "place", dataIndex: "place", title: t("returns.column.now") }]
      : []),
    { key: "toDo", dataIndex: "toDo", title: t("returns.column.toDo") },
  ];
  return (
    <RowsTable<ReturnRow>
      label={t("nav.returns")}
      className={styles.table}
      columns={columns}
      rows={rows}
    />
  );
}

export function ReturnsView({ list, rows, view, setView, online }: ReturnsWorkflow) {
  const { t } = useLanguage();
  const isWide = useIsWide();
  return (
    <PagedView
      title={t("nav.returns")}
      list={list}
      count={rows.length}
      isCards={!isWide}
      offline={t("returns.offline")}
      words={{
        loading: t("returns.loading"),
        errorTitle: t("returns.error.title"),
        errorBody: t("parcels.error.body"),
        pages: t("returns.pages"),
      }}
      controls={
        <Choice
          label={t("returns.view")}
          value={view}
          isDisabled={!online}
          options={VIEWS.map((value) => ({ value, label: t(`returns.view.${value}`) }))}
          onChange={setView}
        />
      }
      nothing={
        rows.length > 0
          ? null
          : {
              Icon: RollbackOutlined,
              title: t(`returns.empty.${view}`),
              body: t("returns.empty.body"),
              action: <ButtonLink href={pages.parcels.path}>{t("parcel.goToList")}</ButtonLink>,
              isPart: true,
            }
      }
    >
      <Rows rows={rows} />
    </PagedView>
  );
}
