"use client";

import { LogoutOutlined } from "@ant-design/icons";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { PageId } from "../../lib/navigation/entries";
import { MenuButton } from "./MenuButton";
import { type MenuBadges, MenuList } from "./MenuList";
import styles from "./SideNav.module.css";

export interface SideNavProps {
  entries: readonly PageId[];
  current: PageId | null;
  badges?: MenuBadges | undefined;
  onSignOut: () => void;
}

export function SideNav({ entries, current, badges, onSignOut }: SideNavProps) {
  const { t } = useLanguage();
  return (
    <nav className={styles.nav} aria-label={t("nav.main")}>
      <MenuList entries={entries} current={current} badges={badges} />
      <hr className={styles.divider} />
      <MenuButton Icon={LogoutOutlined} onClick={onSignOut}>
        {t("action.signOut")}
      </MenuButton>
    </nav>
  );
}
