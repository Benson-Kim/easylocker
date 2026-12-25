"use client";

import {
  ClockCircleOutlined,
  CloseCircleFilled,
  CloudUploadOutlined,
  DeleteOutlined,
  DesktopOutlined,
  MobileOutlined,
  PlusOutlined,
} from "@ant-design/icons";
import { Button } from "antd";
import { useRef } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { ErrorState } from "../../components/ErrorState";
import { Notice } from "../../components/Notice";
import { OfflineNote } from "../../components/OfflineNote";
import { PageHeader } from "../../components/PageHeader";
import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { StateMessage } from "../../components/StateMessage";
import { StatusTag } from "../../components/StatusTag";
import { useNow } from "../../lib/clock/ClockProvider";
import { formatReference } from "../../lib/format/reference";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { useIsWide } from "../../theme/useIsWide";
import { DAY_MS, DRAFT_LIFE_MS } from "../booking/keeping";
import styles from "./Drafts.module.css";
import type { DraftAction, DraftRow } from "./model";
import type { DraftsWorkflow } from "./useDrafts";

interface CardProps {
  row: DraftRow;
  canSend: boolean;
  onAskAgain: () => void;
  onDelete: (key: string, opener: HTMLElement) => void;
}

function Card({ row, canSend, onAskAgain, onDelete }: CardProps) {
  const { t } = useLanguage();
  const { recipient: name, reference } = row;
  const action = (kind: DraftAction) => {
    const named = { "aria-label": t(`drafts.${kind}.named`, { name }) };
    const label = t(`drafts.${kind}`);
    switch (kind) {
      case "send":
        return canSend ? (
          <ButtonLink key={kind} href={row.sendHref} {...named}>
            {label}
          </ButtonLink>
        ) : (
          <Button key={kind} disabled {...named}>
            {label}
          </Button>
        );
      case "ask":
        return (
          <Button key={kind} disabled={!canSend} onClick={onAskAgain} {...named}>
            {label}
          </Button>
        );
      case "edit":
        return (
          <ButtonLink key={kind} href={row.editHref} {...named}>
            {label}
          </ButtonLink>
        );
      case "delete":
        return (
          <Button
            key={kind}
            danger
            onClick={(event) => onDelete(row.key, event.currentTarget)}
            {...named}
          >
            {label}
          </Button>
        );
    }
  };
  return (
    <li className={styles.card}>
      <div className={styles.heading}>
        <h2 className={styles.name}>{name}</h2>
        <StatusTag domain="sync" code={row.status} />
      </div>
      <p>{row.destination}</p>
      <p className={styles.quiet}>{row.savedAt}</p>
      <p>{row.reason}</p>
      {row.endsOn ? <p className={styles.quiet}>{row.endsOn}</p> : null}
      {reference ? (
        <p className={styles.quiet}>
          {t("sync.refused.reference", { reference: formatReference(reference) })}
        </p>
      ) : null}
      {row.actions.length > 0 ? (
        <div className={styles.actions}>{row.actions.map(action)}</div>
      ) : null}
    </li>
  );
}

function DeleteDialog({ removal, onClosed }: DeleteDialogProps) {
  const { t } = useLanguage();
  const keep = useRef<HTMLButtonElement>(null);
  const { row } = removal;
  return (
    <ResponsiveDialog
      open={row !== null}
      title={t("book.discard.title")}
      safeAction={keep}
      onClose={removal.close}
      onClosed={onClosed}
    >
      {row ? <p>{[row.recipient, row.destination, row.savedAt].join(". ")}</p> : null}
      <p>{t("book.discard.consequence")}</p>
      <div className={styles.stack}>
        <Button ref={keep} type="primary" onClick={removal.close}>
          {t("book.discard.keep")}
        </Button>
        <Button danger icon={<DeleteOutlined aria-hidden />} onClick={removal.confirm}>
          {t("book.discard.confirm")}
        </Button>
      </div>
    </ResponsiveDialog>
  );
}

interface DeleteDialogProps {
  removal: DraftsWorkflow["removal"];
  onClosed: () => void;
}

export function DraftsView(workflow: DraftsWorkflow) {
  const { rows, refused, lastDay, online, canSend, elsewhere, canRead, removal } = workflow;
  const { t, plural } = useLanguage();
  const now = useNow();
  const isWide = useIsWide();
  const device = isWide ? "computer" : "phone";
  const page = useRef<HTMLDivElement>(null);
  const opener = useRef<HTMLElement | null>(null);
  if (!canRead) {
    return (
      <ErrorState
        title={t("drafts.error.title")}
        body={t(`drafts.error.${device}`)}
        reference={null}
        at={now}
        onRetry={workflow.readAgain}
      />
    );
  }
  const others = elsewhere > 0 ? <p>{plural("drafts.elsewhere", elsewhere)}</p> : null;
  const content =
    rows.length === 0 ? (
      <StateMessage
        Icon={CloudUploadOutlined}
        title={t("drafts.empty.title")}
        actions={
          canSend ? (
            <ButtonLink type="primary" icon={<PlusOutlined aria-hidden />} href={pages.book.path}>
              {t("parcels.book")}
            </ButtonLink>
          ) : null
        }
      >
        <p>{t(`drafts.empty.${device}`)}</p>
        {others}
      </StateMessage>
    ) : (
      <>
        <PageHeader
          title={t("nav.drafts")}
          detail={<p className={styles.quiet}>{plural("drafts.count", rows.length)}</p>}
        />
        {online ? null : <OfflineNote>{t("drafts.offline")}</OfflineNote>}
        {refused > 0 ? (
          <Notice
            tone="failed"
            Icon={CloseCircleFilled}
            title={plural("drafts.refused", refused)}
            body={t("drafts.refused.body")}
          />
        ) : null}
        {lastDay > 0 ? (
          <Notice
            tone="attention"
            Icon={ClockCircleOutlined}
            title={plural("drafts.lastDay", lastDay)}
            body={t("drafts.lastDay.body", { days: DRAFT_LIFE_MS / DAY_MS })}
          />
        ) : null}
        <Notice
          tone="neutral"
          Icon={isWide ? DesktopOutlined : MobileOutlined}
          title={t(`drafts.where.${device}`)}
          body={t("drafts.where.body")}
        />
        {others}
        <ul className={styles.cards}>
          {rows.map((row) => (
            <Card
              key={row.key}
              row={row}
              canSend={online && canSend}
              onAskAgain={workflow.askAgain}
              onDelete={(key, button) => {
                opener.current = button;
                removal.ask(key);
              }}
            />
          ))}
        </ul>
      </>
    );
  return (
    <div ref={page} tabIndex={-1} className={styles.page}>
      {content}
      <DeleteDialog
        removal={removal}
        onClosed={() => (opener.current?.isConnected ? opener.current : page.current)?.focus()}
      />
    </div>
  );
}
