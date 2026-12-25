"use client";

import type { ReactNode } from "react";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useIsWide } from "../../theme/useIsWide";
import { LanguageSwitch } from "./LanguageSwitch";
import styles from "./PublicPage.module.css";

/** A page for someone who works in no organisation yet, so there is no menu to show. */
export function PublicPage({ banner, children }: { banner?: ReactNode; children: ReactNode }) {
  const { t } = useLanguage();
  const isWide = useIsWide();
  return (
    <>
      <header className={styles.bar}>
        <span className={styles.appName}>{t("app.name")}</span>
        <LanguageSwitch />
      </header>
      {banner}
      <main className={`${styles.page} ${isWide ? styles.card : ""}`}>{children}</main>
    </>
  );
}
