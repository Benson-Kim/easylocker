"use client";

import { Tag } from "antd";

import { useMessages } from "../lib/i18n/LanguageProvider";
import type { Language } from "../lib/i18n/translate";
import { statusEntry, type StatusDomain } from "../lib/status/registry";
import styles from "./StatusTag.module.css";

export interface StatusTagProps {
  domain: StatusDomain;
  code: string;
  lang?: Language;
}

export function StatusTag({ domain, code, lang }: StatusTagProps) {
  const { t } = useMessages(lang);
  const { tone, Icon, label } = statusEntry(domain, code);
  return (
    <Tag
      className={`${styles.tag} ${styles[tone]}`}
      icon={<Icon className={styles.icon ?? ""} aria-hidden />}
      {...(lang ? { lang } : {})}
    >
      {t(label)}
    </Tag>
  );
}
