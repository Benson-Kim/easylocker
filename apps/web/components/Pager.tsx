"use client";

import { LeftOutlined, RightOutlined } from "@ant-design/icons";
import { Button } from "antd";

import { useLanguage } from "../lib/i18n/LanguageProvider";
import styles from "./Pager.module.css";

export interface PagerProps {
  label: string;
  page: number;
  /** Null when there is no page on that side. */
  previous: (() => void) | null;
  next: (() => void) | null;
}

/** The server gives a cursor to the next page and no total, so there are no page numbers to jump to. */
export function Pager({ label, page, previous, next }: PagerProps) {
  const { t } = useLanguage();
  if (!previous && !next) return null;
  return (
    <nav className={styles.pager} aria-label={label}>
      <Button icon={<LeftOutlined aria-hidden />} disabled={!previous} onClick={() => previous?.()}>
        {t("pager.previous")}
      </Button>
      <span role="status">{t("pager.page", { page })}</span>
      <Button
        icon={<RightOutlined aria-hidden />}
        iconPlacement="end"
        disabled={!next}
        onClick={() => next?.()}
      >
        {t("pager.next")}
      </Button>
    </nav>
  );
}
