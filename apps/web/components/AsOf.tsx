"use client";

import { ClockCircleOutlined, ReloadOutlined } from "@ant-design/icons";
import { Button } from "antd";

import { useNow } from "../lib/clock/ClockProvider";
import { useTimeFormat } from "../lib/format/TimeZoneProvider";
import { useLanguage } from "../lib/i18n/LanguageProvider";
import styles from "./AsOf.module.css";
import { type AgeSubject, freshness } from "./freshness";
import { Notice } from "./Notice";

export interface AsOfProps {
  /** The server's `as_of`, never the time this device fetched it. */
  at: number;
  /** Age in milliseconds after which the line becomes a notice. Leave out while offline. */
  staleAfter?: number | undefined;
  onRefresh?: (() => void) | undefined;
  subject?: AgeSubject;
}

export function AsOf({ at, staleAfter, onRefresh, subject = "age" }: AsOfProps) {
  const { t, plural } = useLanguage();
  const format = useTimeFormat();
  const now = useNow();
  const state = freshness({ at, now, staleAfter, subject });
  const text = format.isSameDay(at, now)
    ? t("asOf.today", { time: format.time(at) })
    : t("asOf.earlier", { date: format.date(at), time: format.time(at) });

  if (state.kind === "fresh") {
    return (
      <span className={styles.line}>
        <ClockCircleOutlined className={styles.icon ?? ""} aria-hidden />
        {text}
      </span>
    );
  }
  return (
    <Notice
      tone="neutral"
      Icon={ClockCircleOutlined}
      title={text}
      body={plural(state.age.message, state.age.count)}
      action={
        onRefresh ? (
          <Button icon={<ReloadOutlined aria-hidden />} onClick={onRefresh}>
            {t("action.refresh")}
          </Button>
        ) : undefined
      }
    />
  );
}
