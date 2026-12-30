"use client";

import { EditOutlined, SafetyCertificateOutlined } from "@ant-design/icons";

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
  return (
    <>
      <ol className={styles.timeline}>
        {entries.map(({ key, title, between, when, isUnconfirmed, isOnPaper, isCorrection }) => (
          <li key={key} className={`${styles.handoff} ${isUnconfirmed ? styles.open : ""}`}>
            <span className={styles.handoffTitle}>{title}</span>
            {between ? <span>{between}</span> : null}
            <span className={styles.quiet}>{when}</span>
            {isUnconfirmed ? (
              <span className={styles.unconfirmed}>
                <StatusTag domain="parcel" code="UNKNOWN" />
                {t("parcel.timeline.unconfirmed")}
              </span>
            ) : null}
            {isOnPaper ? (
              <span className={styles.proof}>
                <SafetyCertificateOutlined aria-hidden />
                {t("parcel.timeline.onPaper")}
              </span>
            ) : null}
            {isCorrection ? (
              <span className={styles.proof}>
                <EditOutlined aria-hidden />
                {t("parcel.timeline.corrected")}
              </span>
            ) : null}
          </li>
        ))}
      </ol>
      {hasEarlier ? <p className={styles.quiet}>{t("parcel.timeline.earlier")}</p> : null}
    </>
  );
}
