"use client";

import {
  BellOutlined,
  CheckCircleFilled,
  CheckOutlined,
  LockOutlined,
  MessageOutlined,
  RollbackOutlined,
  SendOutlined,
  ShopOutlined,
} from "@ant-design/icons";
import { Button } from "antd";
import { type ComponentType, useEffect, useRef } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { PagedView } from "../../components/PagedView";
import { RouteLink } from "../../components/RouteLink";
import { WriteProblem } from "../../components/WriteProblem";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import type { NotificationRow } from "./model";
import styles from "./Notifications.module.css";
import type { NotificationKind } from "./port";
import {
  type NotificationsOptions,
  type NotificationsWorkflow,
  useNotifications,
} from "./useNotifications";

export function Notifications(options: NotificationsOptions) {
  return <NotificationsView {...useNotifications(options)} />;
}

const icons: Record<
  NotificationKind,
  ComponentType<{ className?: string; "aria-hidden"?: boolean }>
> = {
  PAYMENT_CLAIMED: MessageOutlined,
  OUT_FOR_DELIVERY: SendOutlined,
  IN_LOCKER: LockOutlined,
  AT_POINT: ShopOutlined,
  DELIVERED: CheckCircleFilled,
  RETURNING: RollbackOutlined,
};

function Row({ row }: { row: NotificationRow }) {
  const { t } = useLanguage();
  const Icon = icons[row.kind];
  return (
    <RouteLink href={row.href} className={`${styles.row} ${row.isNew ? styles.new : ""}`}>
      <Icon aria-hidden className={styles.icon ?? ""} />
      <span className={styles.words}>
        <span className={styles.heading}>
          <span className={row.isNew ? styles.strong : ""}>
            {row.isNew ? t("notifications.new", { title: row.title }) : row.title}
          </span>
          <span className={styles.quiet}>{row.when}</span>
        </span>
        <span>{row.text}</span>
        <span className={styles.quiet}>{row.code}</span>
      </span>
    </RouteLink>
  );
}

function NotificationsView(workflow: NotificationsWorkflow) {
  const { list, rows, online, unread, trouble, isMarked, isMarking, markAllRead } = workflow;
  const { t, plural } = useLanguage();
  const heading = useRef<HTMLHeadingElement>(null);
  // The button goes away with the last unread one, so reading goes on from the title.
  const isAllRead = isMarked && unread === 0;
  useEffect(() => {
    if (isAllRead) heading.current?.focus();
  }, [isAllRead]);
  return (
    <PagedView
      title={t("nav.notifications")}
      list={list}
      count={rows.length}
      headingRef={heading}
      said={isAllRead ? t("notifications.marked") : null}
      offline={t("notifications.offline")}
      words={{
        loading: t("notifications.loading"),
        errorTitle: t("notifications.error.title"),
        errorBody: t("parcels.error.body"),
        pages: t("notifications.pages"),
      }}
      controls={
        unread > 0 ? (
          <div className={styles.controls}>
            <p>{plural("notifications.unread", unread)}</p>
            {trouble ? <WriteProblem problem={trouble} /> : null}
            <Button
              icon={<CheckOutlined aria-hidden />}
              loading={isMarking}
              disabled={!online}
              onClick={markAllRead}
            >
              {t(
                trouble?.kind === "unknown" ? "parcel.action.checkAgain" : "notifications.markAll",
              )}
            </Button>
          </div>
        ) : null
      }
      nothing={
        rows.length > 0
          ? null
          : {
              Icon: BellOutlined,
              title: t("notifications.empty.title"),
              body: t("notifications.empty.body"),
              action: (
                <ButtonLink type="primary" href={pages.parcels.path}>
                  {t("parcel.goToList")}
                </ButtonLink>
              ),
            }
      }
    >
      <ul className={styles.rows}>
        {rows.map((row) => (
          <li key={row.key}>
            <Row row={row} />
          </li>
        ))}
      </ul>
    </PagedView>
  );
}
