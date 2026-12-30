"use client";

import { RouteLink } from "../../components/RouteLink";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { type PageId, pages } from "../../lib/navigation/entries";
import { pageIcons } from "../../components/pageIcons";
import styles from "./MenuList.module.css";

/** Said by a screen reader as `words`. Sighted people see `short`. */
export type MenuBadges = Partial<Record<PageId, { short: string; words: string }>>;

export interface MenuListProps {
  entries: readonly PageId[];
  current: PageId | null;
  badges?: MenuBadges | undefined;
  onSelect?: () => void;
}

/**
 * Plain links with `aria-current`, as the boards draw them. Ant's Menu announces an application
 * menu and adds a second tab stop to every entry.
 */
export function MenuList({ entries, current, badges = {}, onSelect }: MenuListProps) {
  const { t } = useLanguage();
  return (
    <ul className={styles.list}>
      {entries.map((id) => {
        const { label, path } = pages[id];
        const Icon = pageIcons[id];
        const badge = badges[id];
        const isCurrent = id === current;
        return (
          <li key={id}>
            <RouteLink
              href={path}
              className={`${styles.row} ${isCurrent ? styles.current : ""}`}
              {...(isCurrent ? { "aria-current": "page" } : {})}
              {...(onSelect ? { onClick: onSelect } : {})}
            >
              <Icon className={styles.icon ?? ""} aria-hidden />
              {t(label)}
              {badge ? (
                <>
                  <span className={styles.badge} aria-hidden>
                    {badge.short}
                  </span>
                  <span className={styles.unseen}>{` ${badge.words}`}</span>
                </>
              ) : null}
            </RouteLink>
          </li>
        );
      })}
    </ul>
  );
}
