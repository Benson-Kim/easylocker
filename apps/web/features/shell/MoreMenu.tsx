"use client";

import { LogoutOutlined, SwapOutlined } from "@ant-design/icons";
import { useRef } from "react";

import type { OrganisationOption } from "../../components/OrgSwitcher";
import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { PageId } from "../../lib/navigation/entries";
import { roleList } from "../../lib/navigation/roles";
import { MenuButton } from "./MenuButton";
import { type MenuBadges, MenuList } from "./MenuList";
import styles from "./MoreMenu.module.css";

export interface MoreMenuProps {
  open: boolean;
  entries: readonly PageId[];
  current: PageId | null;
  badges?: MenuBadges | undefined;
  personName: string;
  organisation: OrganisationOption;
  /** Null when the person belongs to one organisation only. */
  onChangeOrganisation: (() => void) | null;
  onSignOut: () => void;
  onClose: () => void;
  onClosed: () => void;
}

export function MoreMenu(props: MoreMenuProps) {
  const { open, entries, current, badges, personName, organisation, onChangeOrganisation } = props;
  const { onSignOut, onClose, onClosed } = props;
  const messages = useLanguage();
  const { t } = messages;
  const closeButton = useRef<HTMLButtonElement>(null);
  return (
    <ResponsiveDialog
      open={open}
      title={t("nav.more")}
      safeAction={closeButton}
      onClose={onClose}
      onClosed={onClosed}
      showCloseButton
    >
      <nav aria-label={t("nav.more")}>
        <MenuList entries={entries} current={current} badges={badges} onSelect={onClose} />
      </nav>
      {onChangeOrganisation ? (
        <MenuButton Icon={SwapOutlined} onClick={onChangeOrganisation}>
          {t("organisation.change")}
        </MenuButton>
      ) : null}
      <div className={styles.person}>
        <p className={styles.name}>{personName}</p>
        <p className={styles.role}>
          {t("organisation.roleAt", {
            roles: roleList(organisation.roles, messages),
            organisation: organisation.name,
          })}
        </p>
      </div>
      <MenuButton Icon={LogoutOutlined} onClick={onSignOut}>
        {t("action.signOut")}
      </MenuButton>
    </ResponsiveDialog>
  );
}
