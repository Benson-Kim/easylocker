"use client";

import { RouteLink } from "../../components/RouteLink";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { type PageId, pages } from "../../lib/navigation/entries";
import { pageIcons } from "../../components/pageIcons";
import styles from "./MenuList.module.css";

export interface MenuListProps {
  entries: readonly PageId[];
  current: PageId | null;
  onSelect?: () => void;
}

/**
 * Plain links with `aria-current`, as the boards draw them. Ant's Menu announces an application
 * menu and adds a second tab stop to every entry.
 */
export function MenuList({ entries, current, onSelect }: MenuListProps) {
  const { t } = useLanguage();
  return (
    <ul className={styles.list}>
      {entries.map((id) => {
        const { label, path } = pages[id];
        const Icon = pageIcons[id];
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
            </RouteLink>
          </li>
        );
      })}
    </ul>
  );
}
