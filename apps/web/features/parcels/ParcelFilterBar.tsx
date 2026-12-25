"use client";

import { FilterOutlined, SearchOutlined } from "@ant-design/icons";
import { Button, Input } from "antd";
import { type SyntheticEvent, useRef, useState } from "react";

import { Choice } from "../../components/Choice";
import { Field } from "../../components/Field";
import { ResponsiveDialog } from "../../components/ResponsiveDialog";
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
}

export function ParcelFilterBar(props: ParcelFilterBarProps) {
  const { filters, filterCount, canClear, isDisabled, isOpen, onOpen } = props;
  const { onFilter, onClear } = props;
  const { t } = useLanguage();
  const isWide = useIsWide();
  const [search, setSearch] = useState(filters.search);
  const opener = useRef<HTMLButtonElement>(null);
  const done = useRef<HTMLButtonElement>(null);

  const find = (event: SyntheticEvent) => {
    event.preventDefault();
    onFilter({ search });
  };
  const clear = () => {
    setSearch("");
    onClear();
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
        <form role="search" className={styles.search} onSubmit={find}>
          <Field label={t("parcels.search.label")}>
            {(control) => (
              <div className={styles.find}>
                <Input
                  {...control}
                  type="search"
                  maxLength={120}
                  disabled={isDisabled}
                  placeholder={t("parcels.search.placeholder")}
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                />
                <Button
                  htmlType="submit"
                  disabled={isDisabled}
                  aria-label={t("parcels.search.find")}
                  icon={<SearchOutlined aria-hidden />}
                />
              </div>
            )}
          </Field>
        </form>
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
        safeAction={done}
        onClose={() => onOpen(false)}
        onClosed={() => opener.current?.focus()}
      >
        <ParcelFilterFields {...fields} isCompact={false} />
        <div className={styles.actions}>
          <Button ref={done} type="primary" onClick={() => onOpen(false)}>
            {t("parcels.filter.done")}
          </Button>
          <Button onClick={clear}>{t("parcels.filter.clear")}</Button>
        </div>
      </ResponsiveDialog>
    </section>
  );
}
