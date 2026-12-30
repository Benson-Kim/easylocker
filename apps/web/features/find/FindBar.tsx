"use client";

import { SearchOutlined } from "@ant-design/icons";
import { type FormEvent, useState } from "react";

import { RouteLink } from "../../components/RouteLink";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { FIND_PATH } from "../../lib/navigation/entries";
import { useIsWide } from "../../theme/useIsWide";
import styles from "./FindBar.module.css";

/** Looks for a parcel from any page: a field in the top bar, or on a phone the way to the page. */
export function FindBar({ onFind }: { onFind: (text: string) => void }) {
  const { t } = useLanguage();
  const isWide = useIsWide();
  const [text, setText] = useState("");
  if (!isWide) {
    return (
      <RouteLink href={FIND_PATH} className={styles.open} aria-label={t("nav.find")}>
        <SearchOutlined aria-hidden />
      </RouteLink>
    );
  }
  const find = (event: FormEvent) => {
    event.preventDefault();
    if (text.trim() === "") return;
    onFind(text.trim());
    setText("");
  };
  return (
    <form role="search" aria-label={t("nav.find")} className={styles.bar} onSubmit={find}>
      <input
        type="search"
        className={styles.field}
        aria-label={t("nav.find")}
        placeholder={t("nav.find")}
        maxLength={120}
        autoComplete="off"
        value={text}
        onChange={(event) => setText(event.target.value)}
      />
      <button type="submit" className={styles.go} aria-label={t("parcels.search.find")}>
        <SearchOutlined aria-hidden />
      </button>
    </form>
  );
}
