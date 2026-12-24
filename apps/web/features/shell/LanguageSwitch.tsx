"use client";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { otherLanguage } from "../../lib/i18n/translate";
import styles from "./LanguageSwitch.module.css";

export function LanguageSwitch() {
  const { language, setLanguage, t } = useLanguage();
  const other = otherLanguage(language);
  return (
    <button type="button" lang={other} className={styles.switch} onClick={() => setLanguage(other)}>
      {t(`language.${other}`)}
    </button>
  );
}
