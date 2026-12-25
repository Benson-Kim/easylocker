"use client";

import { CheckOutlined, DownOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useRef } from "react";

import { useLanguage } from "../lib/i18n/LanguageProvider";
import { roleList } from "../lib/navigation/roles";
import styles from "./OrgSwitcher.module.css";
import { ResponsiveDialog } from "./ResponsiveDialog";

export interface OrganisationOption {
  id: string;
  name: string;
  /** Every role the person holds there. */
  roles: readonly string[];
}

export interface OrgSwitcherProps {
  organisations: readonly OrganisationOption[];
  current: OrganisationOption;
  open: boolean;
  onOpen: () => void;
  onClose: () => void;
  onClosed: () => void;
  onSwitch: (organisationId: string) => void;
}

function initials(name: string): string {
  return name
    .split(/\s+/)
    .slice(0, 2)
    .map((word) => word.charAt(0).toUpperCase())
    .join("");
}

function Avatar({ name, large = false }: { name: string; large?: boolean }) {
  return (
    <span
      className={`${styles.avatar} ${large ? styles.large : ""}`}
      aria-hidden
      data-initials={initials(name)}
    />
  );
}

export function OrgSwitcher(props: OrgSwitcherProps) {
  const { organisations, current, open, onOpen, onClose, onClosed, onSwitch } = props;
  const messages = useLanguage();
  const { t } = messages;
  const closeButton = useRef<HTMLButtonElement>(null);

  if (organisations.length <= 1) {
    return (
      <span className={styles.trigger}>
        <Avatar name={current.name} />
        <span className={styles.name}>{current.name}</span>
      </span>
    );
  }
  return (
    <>
      <button
        type="button"
        className={`${styles.trigger} ${styles.pressable}`}
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-label={t("organisation.trigger", { name: current.name })}
        onClick={onOpen}
      >
        <Avatar name={current.name} />
        <span className={styles.name}>{current.name}</span>
        <DownOutlined className={styles.arrow ?? ""} aria-hidden />
      </button>
      <ResponsiveDialog
        open={open}
        title={t("organisation.which")}
        safeAction={closeButton}
        onClose={onClose}
        onClosed={onClosed}
      >
        <ul className={styles.list}>
          {organisations.map(({ id, name, roles }) => {
            const inUse = id === current.id;
            return (
              <li key={id}>
                <button
                  type="button"
                  className={`${styles.option} ${inUse ? styles.inUse : ""}`}
                  {...(inUse ? { "aria-current": "true" } : {})}
                  onClick={() => onSwitch(id)}
                >
                  <Avatar name={name} large />
                  <span className={styles.words}>
                    <span className={styles.optionName}>{name}</span>
                    <span className={styles.roles}>
                      {t("organisation.youAre", { roles: roleList(roles, messages) })}
                    </span>
                  </span>
                  {inUse ? (
                    <span className={styles.badge}>
                      <CheckOutlined aria-hidden />
                      {t("organisation.inUse")}
                    </span>
                  ) : null}
                </button>
              </li>
            );
          })}
        </ul>
        <Button ref={closeButton} onClick={onClose}>
          {t("action.close")}
        </Button>
      </ResponsiveDialog>
    </>
  );
}
