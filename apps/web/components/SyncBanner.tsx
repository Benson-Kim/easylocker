"use client";

import {
  CheckCircleFilled,
  CloseCircleFilled,
  DisconnectOutlined,
  QuestionCircleOutlined,
  SyncOutlined,
} from "@ant-design/icons";
import { Button } from "antd";
import type { ComponentType } from "react";

import { useNow } from "../lib/clock/ClockProvider";
import { formatReference } from "../lib/format/reference";
import type { TimeFormat } from "../lib/format/values";
import { useTimeFormat } from "../lib/format/TimeZoneProvider";
import { useLanguage } from "../lib/i18n/LanguageProvider";
import type { Translator } from "../lib/i18n/translate";
import { Notice } from "./Notice";
import { type DeviceKind, type SyncNotice, syncNotices, type SyncState } from "./syncNotices";

export interface SyncBannerProps extends SyncState {
  device: DeviceKind;
  onOpenRefused: () => void;
}

const icons: Record<
  SyncNotice["kind"],
  ComponentType<{ className?: string; "aria-hidden"?: boolean }>
> = {
  offlineNothingWaiting: DisconnectOutlined,
  offlineWaiting: DisconnectOutlined,
  sending: SyncOutlined,
  sent: CheckCircleFilled,
  refused: CloseCircleFilled,
  noReply: QuestionCircleOutlined,
};

interface WordsContext {
  messages: Translator;
  format: TimeFormat;
  device: DeviceKind;
  lastSynced: string;
}

function wordsFor(
  notice: SyncNotice,
  { messages: { t, plural }, format, device, lastSynced }: WordsContext,
): { title: string; body: string } {
  switch (notice.kind) {
    case "offlineNothingWaiting":
      return {
        title: t("sync.offline.title"),
        body: `${t(`sync.offline.nothing.${device}`)} ${lastSynced}`,
      };
    case "offlineWaiting":
      return {
        title: t("sync.offline.title"),
        body: `${plural(`sync.offline.waiting.${device}`, notice.waiting)} ${lastSynced}`,
      };
    case "sending":
      return {
        title: plural("sync.sending.title", notice.total),
        body: t("sync.sending.body", { done: notice.done, total: notice.total }),
      };
    case "sent":
      return {
        title: t("sync.sent.title", { time: format.time(notice.at) }),
        body: plural("sync.sent.body", notice.count),
      };
    case "refused": {
      const { count, fix, reference } = notice.refused;
      return {
        title: plural("sync.refused.title", count),
        body: [
          plural(`sync.refused.saved.${device}`, count),
          t(`sync.refused.fix.${fix}`),
          reference ? t("sync.refused.reference", { reference: formatReference(reference) }) : "",
        ]
          .join(" ")
          .trim(),
      };
    }
    case "noReply":
      return {
        title: plural("sync.noReply.title", notice.count),
        body: plural(`sync.noReply.body.${device}`, notice.count),
      };
  }
}

export function SyncBanner({ device, onOpenRefused, ...state }: SyncBannerProps) {
  const messages = useLanguage();
  const format = useTimeFormat();
  const now = useNow();
  const { t } = messages;

  const lastSynced = (() => {
    const at = state.lastSyncedAt;
    if (at === null) return t("sync.lastSynced.never");
    const time = format.time(at);
    return format.isSameDay(at, now)
      ? t("sync.lastSynced.today", { time })
      : t("sync.lastSynced.earlier", { date: format.date(at), time });
  })();

  return syncNotices(state).map((notice) => (
    <Notice
      key={notice.kind}
      banner
      tone={notice.tone}
      Icon={icons[notice.kind]}
      {...wordsFor(notice, { messages, format, device, lastSynced })}
      action={
        notice.kind === "refused" ? (
          <Button onClick={onOpenRefused}>{t("sync.refused.open")}</Button>
        ) : undefined
      }
    />
  ));
}
