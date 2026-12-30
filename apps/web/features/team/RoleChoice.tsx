"use client";

import { Radio } from "antd";
import { useId } from "react";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { SELLER_ROLES, type SellerRole } from "./port";
import styles from "./Team.module.css";

export interface RoleChoiceProps {
  value: SellerRole;
  isDisabled: boolean;
  onChange: (role: SellerRole) => void;
}

/** One role, because an administrator can already do everything that staff can. */
export function RoleChoice({ value, isDisabled, onChange }: RoleChoiceProps) {
  const { t } = useLanguage();
  const labelId = useId();
  return (
    <div className={styles.stack}>
      <p id={labelId} className={styles.strong}>
        {t("team.role")}
      </p>
      <Radio.Group
        className={styles.stack ?? ""}
        aria-labelledby={labelId}
        value={value}
        disabled={isDisabled}
        onChange={(event) => onChange(event.target.value as SellerRole)}
      >
        {SELLER_ROLES.map((role) => (
          <Radio
            key={role}
            value={role}
            className={`${styles.option} ${role === value ? styles.chosen : ""}`}
          >
            <span className={styles.words}>
              <span className={styles.strong}>{t(`team.role.${role}`)}</span>
              <span>{t(`team.role.${role}.can`)}</span>
              <span className={styles.quiet}>{t(`team.role.${role}.cannot`)}</span>
            </span>
          </Radio>
        ))}
      </Radio.Group>
    </div>
  );
}
