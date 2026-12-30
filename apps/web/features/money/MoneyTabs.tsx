"use client";

import { RouteLink } from "../../components/RouteLink";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages, STATEMENTS_PATH } from "../../lib/navigation/entries";
import styles from "./Money.module.css";

const tabs = [
  { key: "balance", href: pages.money.path },
  { key: "statements", href: STATEMENTS_PATH },
] as const;

export function MoneyTabs({ current }: { current: (typeof tabs)[number]["key"] }) {
  const { t } = useLanguage();
  return (
    <nav aria-label={t("money.tabs")} className={styles.tabs}>
      {tabs.map(({ key, href }) => (
        <RouteLink
          key={key}
          href={href}
          className={`${styles.tab} ${key === current ? styles.current : ""}`}
          {...(key === current ? { "aria-current": "page" } : {})}
        >
          {t(`money.tab.${key}`)}
        </RouteLink>
      ))}
    </nav>
  );
}
