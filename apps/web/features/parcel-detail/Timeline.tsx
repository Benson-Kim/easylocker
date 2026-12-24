"use client";

import { StatusTag } from "../../components/StatusTag";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { TimelineEntry } from "./model";
import styles from "./ParcelDetail.module.css";

export interface TimelineProps {
  entries: readonly TimelineEntry[];
  hasEarlier: boolean;
}

export function Timeline({ entries, hasEarlier }: TimelineProps) {
  const { t } = useLanguage();
  if (entries.length === 0) return <p>{t("parcel.timeline.empty")}</p>;
  return (
    <>
      <ol className={styles.timeline}>
        {entries.map(({ key, title, when, isUnconfirmed, isOnPaper }) => (
          <li key={key} className={styles.handoff}>
            <span className={styles.handoffTitle}>{title}</span>
            <span className={styles.quiet}>{when}</span>
            {isUnconfirmed ? (
              <span className={styles.unconfirmed}>
                <StatusTag domain="parcel" code="UNKNOWN" />
                {t("parcel.timeline.unconfirmed")}
              </span>
            ) : null}
            {isOnPaper ? <span>{t("parcel.timeline.onPaper")}</span> : null}
          </li>
        ))}
      </ol>
      {hasEarlier ? <p className={styles.quiet}>{t("parcel.timeline.earlier")}</p> : null}
    </>
  );
}
