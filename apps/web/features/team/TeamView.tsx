"use client";

import "../../lib/i18n/admin";

import {
  CheckCircleFilled,
  EditOutlined,
  ExclamationCircleFilled,
  PlusOutlined,
  TeamOutlined,
} from "@ant-design/icons";
import { Button, type TableProps } from "antd";
import { useRef } from "react";

import { moveTo } from "../../components/moveTo";
import { Notice } from "../../components/Notice";
import { PagedView } from "../../components/PagedView";
import { RowsTable } from "../../components/RowsTable";
import { StatusTag } from "../../components/StatusTag";
import { formatPhone } from "../../lib/format/phone";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useIsWide } from "../../theme/useIsWide";
import type { TeamRow } from "./model";
import styles from "./Team.module.css";
import { TeamDialog } from "./TeamDialog";
import type { TeamDialog as Dialog, TeamNews, TeamWorkflow } from "./useTeam";

type Open = (dialog: Dialog) => void;

function News({ news }: { news: TeamNews }) {
  const { t } = useLanguage();
  switch (news.kind) {
    case "invited":
    case "added":
      return (
        <Notice
          tone="done"
          Icon={CheckCircleFilled}
          title={t(`team.${news.kind}.title`, { name: news.name })}
          body={t(`team.${news.kind}.body`, {
            phone: formatPhone(news.phone),
            role: t(`team.role.${news.role}`),
          })}
        />
      );
    case "roleChanged":
      return (
        <Notice
          tone="done"
          Icon={CheckCircleFilled}
          title={t("team.roleChanged.title", { name: news.name })}
          body={t(`team.role.${news.role}.can`)}
        />
      );
    case "removed":
    case "withdrawn":
      return (
        <Notice
          tone="done"
          Icon={CheckCircleFilled}
          title={t(`team.${news.kind}.title`, { name: news.name })}
          body={t(`team.${news.kind}.body`)}
        />
      );
    case "changed":
      return (
        <Notice
          tone="attention"
          Icon={EditOutlined}
          title={t("team.changed.title")}
          body={t("team.changed.body", { name: news.name })}
        />
      );
    case "lastAdministrator":
      return (
        <Notice
          tone="attention"
          Icon={ExclamationCircleFilled}
          title={t("team.last.title")}
          body={news.isYou ? t("team.last.yourself") : t("team.last.someone", { name: news.name })}
        />
      );
  }
}

interface RowProps {
  row: TeamRow;
  online: boolean;
  onOpen: Open;
}

function Name({ row }: { row: TeamRow }) {
  const { t } = useLanguage();
  return <>{row.isYou ? t("team.you", { name: row.name }) : row.name}</>;
}

function Actions({ row, online, onOpen }: RowProps) {
  const { t } = useLanguage();
  const { name, isYou, canChangeRole, canRemove, isOnlyAdministrator } = row;
  const isInvited = row.status === "invited";
  if (isOnlyAdministrator) return <p className={styles.quiet}>{t("team.onlyAdministrator")}</p>;
  if (!canChangeRole && !canRemove) return null;
  return (
    <div className={styles.rowActions}>
      {canChangeRole ? (
        <Button
          disabled={!online}
          aria-label={isYou ? t("team.change.own") : t("team.change.named", { name })}
          onClick={() => onOpen({ kind: "role", row })}
        >
          {t("team.change")}
        </Button>
      ) : null}
      {canRemove ? (
        <Button
          danger={!isInvited}
          disabled={!online}
          aria-label={t(isInvited ? "team.withdraw.named" : "team.remove.named", { name })}
          onClick={() => onOpen({ kind: "remove", row })}
        >
          {t(isInvited ? "team.withdraw.open" : "team.remove.confirm")}
        </Button>
      ) : null}
    </div>
  );
}

function Rows({ rows, ...rest }: Omit<RowProps, "row"> & { rows: readonly TeamRow[] }) {
  const { t } = useLanguage();
  const isWide = useIsWide();
  if (!isWide) {
    return (
      <ul className={styles.cards}>
        {rows.map((row) => (
          <li key={row.key} className={styles.card}>
            <div className={styles.line}>
              <h2 className={styles.name}>
                <Name row={row} />
              </h2>
              <StatusTag domain="member" code={row.status} />
            </div>
            {row.phone ? <p>{row.phone}</p> : null}
            <p>{row.role}</p>
            {row.invited ? <p className={styles.quiet}>{row.invited}</p> : null}
            <Actions row={row} {...rest} />
          </li>
        ))}
      </ul>
    );
  }
  const columns: NonNullable<TableProps<TeamRow>["columns"]> = [
    {
      key: "name",
      title: t("team.column.name"),
      width: "20%",
      render: (_, row) => <Name row={row} />,
    },
    {
      key: "phone",
      dataIndex: "phone",
      title: t("signIn.phone"),
      width: "17%",
      className: styles.phone ?? "",
    },
    { key: "role", dataIndex: "role", title: t("team.role"), width: "14%" },
    {
      key: "status",
      title: t("parcels.column.status"),
      width: "16%",
      render: (_, row) => (
        <span className={styles.cell}>
          <StatusTag domain="member" code={row.status} />
          {row.invited ? <span className={styles.quiet}>{row.invited}</span> : null}
        </span>
      ),
    },
    {
      key: "actions",
      title: t("recipients.actions"),
      width: "33%",
      render: (_, row) => <Actions row={row} {...rest} />,
    },
  ];
  return (
    <RowsTable<TeamRow>
      label={t("nav.team")}
      className={styles.table}
      columns={columns}
      rows={rows}
    />
  );
}

export function TeamView(workflow: TeamWorkflow) {
  const { list, rows, isWhole, online, canManage, news, open } = workflow;
  const { t } = useLanguage();
  const isWide = useIsWide();
  const opener = useRef<HTMLElement | null>(null);
  const newsBox = useRef<HTMLDivElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);

  const start: Open = (dialog) => {
    opener.current = document.activeElement as HTMLElement | null;
    open(dialog);
  };
  const returnFocus = () => {
    if (newsBox.current) return moveTo(newsBox.current);
    (opener.current?.isConnected ? opener.current : heading.current)?.focus();
  };
  const invite = canManage ? (
    <Button
      type="primary"
      icon={<PlusOutlined aria-hidden />}
      disabled={!online}
      onClick={() => start({ kind: "invite" })}
    >
      {t("team.invite")}
    </Button>
  ) : null;
  const newsPart = news ? (
    <div ref={newsBox} tabIndex={-1} className={styles.news}>
      <News news={news} />
    </div>
  ) : null;
  const hasFailed = list.state.kind === "failed";
  const [first] = rows;
  const isAlone = isWhole && rows.length === 1 && first?.isYou === true && news === null;
  return (
    <>
      {hasFailed ? newsPart : null}
      <PagedView
        title={t("nav.team")}
        action={invite}
        list={list}
        count={rows.length}
        isCards={!isWide}
        headingRef={heading}
        offline={t("team.offline")}
        words={{
          loading: t("team.loading"),
          errorTitle: t("team.error.title"),
          errorBody: t("organisation.error.body"),
          pages: t("team.pages"),
        }}
        controls={hasFailed ? null : newsPart}
        nothing={
          rows.length === 0 || isAlone
            ? {
                Icon: TeamOutlined,
                title: t("team.empty.title"),
                body: t("team.empty.body"),
                action: invite,
              }
            : null
        }
      >
        <Rows rows={rows} online={online} onOpen={start} />
      </PagedView>
      <TeamDialog workflow={workflow} onClosed={returnFocus} />
    </>
  );
}
