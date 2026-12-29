"use client";

import type { Wait } from "../lib/api/failure";
import { useNow } from "../lib/clock/ClockProvider";
import { useTimeFormat } from "../lib/format/TimeZoneProvider";
import { useLanguage } from "../lib/i18n/LanguageProvider";

/**
 * When somebody can go on, and whether that moment has come. Nothing asks again by itself, because
 * every try counts.
 */
export function useWaitWords(wait: Wait | null | undefined) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const now = useNow();
  const until = wait?.until ?? null;
  const isOver = until === null || until <= now;
  return {
    isOver,
    when: isOver
      ? t("error.wait.over")
      : format.date(until) === format.date(now)
        ? t("error.wait.until", { time: format.time(until) })
        : t("error.wait.untilDay", { date: format.date(until), time: format.time(until) }),
  };
}
