"use client";

import { MenuOutlined } from "@ant-design/icons";

import { useMessages } from "../lib/i18n/LanguageProvider";
import type { Language } from "../lib/i18n/translate";
import { type PageId, pages } from "../lib/navigation/entries";
import { pageIcons } from "./pageIcons";
import styles from "./BottomNav.module.css";
import { RouteLink } from "./RouteLink";
import { useBarHeight } from "./useBarHeight";

export interface BottomNavProps {
  tabs: readonly PageId[];
  current: PageId | null;
  lang?: Language;
  moreOpen: boolean;
  onOpenMore: () => void;
}

export function BottomNav({ tabs, current, lang, moreOpen, onOpenMore }: BottomNavProps) {
  const { t } = useMessages(lang);
  const bar = useBarHeight<HTMLElement>("nav");
  const isCurrentUnderMore = current !== null && !tabs.includes(current);
  return (
    <nav ref={bar} className={styles.nav} aria-label={t("nav.main")}>
      {tabs.map((id) => {
        const { label, path } = pages[id];
        const Icon = pageIcons[id];
        const isCurrent = id === current;
        return (
          <RouteLink
            key={id}
            href={path}
            className={`${styles.tab} ${isCurrent ? styles.current : ""}`}
            {...(isCurrent ? { "aria-current": "page" } : {})}
          >
            <span className={styles.pill}>
              <Icon className={styles.icon ?? ""} aria-hidden />
            </span>
            <span className={styles.label}>{t(label)}</span>
          </RouteLink>
        );
      })}
      <button
        type="button"
        className={`${styles.tab} ${isCurrentUnderMore ? styles.current : ""}`}
        aria-haspopup="dialog"
        aria-expanded={moreOpen}
        onClick={onOpenMore}
      >
        <span className={styles.pill}>
          <MenuOutlined className={styles.icon ?? ""} aria-hidden />
        </span>
        <span className={styles.label}>{t("nav.more")}</span>
      </button>
    </nav>
  );
}
