"use client";

import { FilterOutlined } from "@ant-design/icons";
import { Button, type InputRef } from "antd";
import { type RefObject, useRef, useState } from "react";

import { Choice } from "../../components/Choice";
import { ResponsiveDialog } from "../../components/ResponsiveDialog";
import { SearchBox } from "../../components/SearchBox";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useIsWide } from "../../theme/useIsWide";
import styles from "./ParcelFilterBar.module.css";
import { ParcelFilterFields } from "./ParcelFilterFields";
import type { ParcelFilters } from "./port";

export interface ParcelFilterBarProps {
  filters: ParcelFilters;
  filterCount: number;
  /** False while the page itself offers it. */
  canClear: boolean;
  /** Without a network nothing can be looked up. */
  isDisabled: boolean;
  isOpen: boolean;
  onOpen: (isOpen: boolean) => void;
  onFilter: (change: Partial<ParcelFilters>) => void;
  onClear: () => void;
  searchBox: RefObject<InputRef | null>;
}

export function ParcelFilterBar(props: ParcelFilterBarProps) {
  const { filters, filterCount, canClear, isDisabled, isOpen, onOpen } = props;
  const { onFilter, onClear, searchBox } = props;
  const { t } = useLanguage();
  const isWide = useIsWide();
  const [search, setSearch] = useState(filters.search);
  const [asked, setAsked] = useState(filters.search);
  // The page can clear the search as well, and then the words have to go from here too.
  if (asked !== filters.search) {
    setAsked(filters.search);
    setSearch(filters.search);
  }
  const opener = useRef<HTMLButtonElement>(null);
  /** At the top, so a long list of choices opens at its start. */
  const close = useRef<HTMLButtonElement>(null);

  const clear = () => {
    setSearch("");
    onClear();
    if (!isOpen) searchBox.current?.focus();
  };
  const fields = { filters, onFilter, isDisabled };

  return (
    <section className={styles.bar} aria-label={t("parcels.filter.title")}>
      <Choice
        label={t("parcels.view")}
        isDisabled={isDisabled}
        value={filters.needsAttention ? "attention" : "all"}
        options={[
          { value: "all", label: t("parcels.view.all") },
          { value: "attention", label: t("parcels.filter.needsAttention") },
        ]}
        onChange={(view) => onFilter({ needsAttention: view === "attention" })}
      />
      <div className={styles.row}>
        <div className={styles.search}>
          <SearchBox
            label={t("parcels.search.label")}
            placeholder={t("parcels.search.placeholder")}
            value={search}
            inputRef={searchBox}
            isDisabled={isDisabled}
            onChange={setSearch}
            onFind={() => onFilter({ search })}
          />
        </div>
        {isWide ? <ParcelFilterFields {...fields} isCompact /> : null}
      </div>
      {isWide ? null : (
        <Button
          ref={opener}
          icon={<FilterOutlined aria-hidden />}
          aria-haspopup="dialog"
          disabled={isDisabled}
          onClick={() => onOpen(true)}
        >
          {filterCount > 0
            ? t("parcels.filter.openCount", { count: filterCount })
            : t("parcels.filter.open")}
        </Button>
      )}
      {canClear ? (
        <div>
          <Button onClick={clear}>{t("parcels.filter.clear")}</Button>
        </div>
      ) : null}
      <ResponsiveDialog
        open={isOpen && !isWide}
        title={t("parcels.filter.dialog")}
        safeAction={close}
        showCloseButton
        onClose={() => onOpen(false)}
        onClosed={() => opener.current?.focus()}
      >
        <ParcelFilterFields {...fields} isCompact={false} />
        <div className={styles.actions}>
          <Button type="primary" onClick={() => onOpen(false)}>
            {t("parcels.filter.done")}
          </Button>
          <Button onClick={clear}>{t("parcels.filter.clear")}</Button>
        </div>
      </ResponsiveDialog>
    </section>
  );
}
