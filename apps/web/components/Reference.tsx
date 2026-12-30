"use client";

import { formatReference } from "../lib/format/reference";
import { useTimeFormat } from "../lib/format/TimeZoneProvider";
import { useLanguage } from "../lib/i18n/LanguageProvider";
import { CopyButton } from "./CopyButton";
import styles from "./Reference.module.css";

export interface ReferenceProps {
  code: string;
  at: number;
}

export function Reference({ code, at }: ReferenceProps) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const shown = formatReference(code);
  return (
    <div className={styles.box}>
      <div>
        <p className={styles.quiet}>{t("reference.label")}</p>
        <p className={styles.code}>{shown}</p>
        <p className={styles.quiet}>
          {t("reference.at", { date: format.date(at), time: format.time(at) })}
        </p>
      </div>
      <CopyButton text={shown.replace("\u00a0", " ")} />
    </div>
  );
}
