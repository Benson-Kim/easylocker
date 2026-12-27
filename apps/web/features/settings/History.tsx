"use client";

import { CalendarOutlined, CheckCircleFilled } from "@ant-design/icons";
import { Button } from "antd";

import { Section } from "../../components/Section";
import { OffWhy } from "../../components/staff/OffWhy";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { ToneTag } from "../../components/staff/ToneTag";
import { shortId } from "../../components/staff/words";
import { useNow } from "../../lib/clock/ClockProvider";
import { DEFAULT_TIME_ZONE } from "../../lib/format/defaults";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { unbroken } from "../../lib/format/values";
import type { Language } from "../../lib/i18n/translate";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { plannedIn, valueBefore, valueWords } from "./model";
import type { PastValue, SettingDetails } from "./port";

/** With the year, because values stay for years and are planned across one. */
export function dayWords(at: number, language: Language): string {
  const words = new Intl.DateTimeFormat(language === "sw" ? "sw-KE" : "en-GB", {
    timeZone: DEFAULT_TIME_ZONE,
    dateStyle: "long",
  });
  return unbroken(words.format(at));
}

export interface HistoryProps {
  setting: SettingDetails;
  onTakeBack: ((plan: PastValue) => void) | null;
}

export function History({ setting, onTakeBack }: HistoryProps) {
  const messages = useLanguage();
  const { t, language } = messages;
  const format = useTimeFormat();
  const { isMe, online } = useStaff();
  const now = useNow();
  const { history, value: current } = setting;
  if (!history) {
    return (
      <Section title={t("setting.history")}>
        <OffWhy>{t("setting.history.unread")}</OffWhy>
      </Section>
    );
  }
  const { items, hasMore } = history;
  const planned = plannedIn(items, now);
  const inForce = valueBefore(items, now + 1);
  const isChange = (one: PastValue) =>
    one.value !== (valueBefore(items, one.from)?.value ?? current);
  return (
    <Section title={t("setting.history")}>
      {items.length === 0 ? <p>{t("setting.history.none")}</p> : null}
      <ol className={styles.cards}>
        {items.map((one) => {
          const isPlanned = planned.includes(one) && isChange(one);
          const when = `${dayWords(one.savedAt, language)}, ${format.time(one.savedAt)}`;
          return (
            <li key={one.id} className={styles.card}>
              <span className={styles.strong}>{valueWords(one.value, setting, messages)}</span>
              <span>
                {t("setting.history.from", {
                  date: `${dayWords(one.from, language)}, ${format.time(one.from)}`,
                })}
              </span>
              <span className={styles.quiet}>
                {isMe(one.by)
                  ? t("setting.history.byYou", { when })
                  : t("setting.history.by", { when, who: shortId(one.by) })}
              </span>
              {one.approvedBy ? (
                <span className={styles.quiet}>
                  {isMe(one.approvedBy)
                    ? t("setting.history.agreedByYou")
                    : t("setting.history.agreedBy", { who: shortId(one.approvedBy) })}
                </span>
              ) : null}
              {one.reason ? <span>{one.reason}</span> : null}
              {isPlanned ? (
                <ToneTag tone="attention" Icon={CalendarOutlined}>
                  {t("setting.history.planned")}
                </ToneTag>
              ) : null}
              {one === inForce ? (
                <ToneTag tone="done" Icon={CheckCircleFilled}>
                  {t("setting.history.inForce")}
                </ToneTag>
              ) : null}
              {isPlanned && onTakeBack ? (
                <Button disabled={!online} onClick={() => onTakeBack(one)}>
                  {t("setting.takeBack")}
                </Button>
              ) : null}
            </li>
          );
        })}
      </ol>
      {hasMore ? <OffWhy>{t("setting.history.more")}</OffWhy> : null}
    </Section>
  );
}
