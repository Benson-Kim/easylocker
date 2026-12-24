"use client";

import { ExclamationCircleOutlined, FilterOutlined, SearchOutlined } from "@ant-design/icons";
import { Button, Checkbox, Input, Select } from "antd";
import { type SyntheticEvent, useId, useState } from "react";

import { Field } from "../../components/Field";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { MessageKey } from "../../lib/i18n/translate";
import { statusCodes, statusEntry } from "../../lib/status/registry";
import styles from "./ParcelFilterBar.module.css";
import type { DestinationFilter, ParcelFilters } from "./port";

const DESTINATIONS = [
  { value: "DOOR", label: "destination.door" },
  { value: "POINT", label: "destination.point" },
  { value: "LOCKER", label: "destination.locker" },
] as const satisfies readonly { value: DestinationFilter; label: MessageKey }[];

const STATUSES = statusCodes("parcel").filter((code) => code !== "UNKNOWN");

export interface ParcelFilterBarProps {
  filters: ParcelFilters;
  filterCount: number;
  isFiltered: boolean;
  onFilter: (change: Partial<ParcelFilters>) => void;
  onClear: () => void;
}

export function ParcelFilterBar(props: ParcelFilterBarProps) {
  const { filters, filterCount, isFiltered, onFilter, onClear } = props;
  const { t } = useLanguage();
  const [isOpen, setIsOpen] = useState(filterCount > 0);
  const [search, setSearch] = useState(filters.search);
  const panelId = useId();

  const find = (event: SyntheticEvent) => {
    event.preventDefault();
    onFilter({ search });
  };
  const clear = () => {
    setSearch("");
    onClear();
  };

  return (
    <section className={styles.bar} aria-label={t("parcels.filter.title")}>
      <form role="search" className={styles.search} onSubmit={find}>
        <Input
          type="search"
          maxLength={120}
          aria-label={t("parcels.search.label")}
          placeholder={t("parcels.search.placeholder")}
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
        <Button htmlType="submit" icon={<SearchOutlined aria-hidden />}>
          {t("parcels.search.find")}
        </Button>
      </form>
      <div className={styles.quick}>
        <Button
          type={filters.needsAttention ? "primary" : "default"}
          aria-pressed={filters.needsAttention}
          icon={<ExclamationCircleOutlined aria-hidden />}
          onClick={() => onFilter({ needsAttention: !filters.needsAttention })}
        >
          {t("parcels.filter.needsAttention")}
        </Button>
        <Button
          icon={<FilterOutlined aria-hidden />}
          aria-expanded={isOpen}
          aria-controls={panelId}
          onClick={() => setIsOpen((open) => !open)}
        >
          {filterCount > 0
            ? t("parcels.filter.openCount", { count: filterCount })
            : t("parcels.filter.open")}
        </Button>
        {isFiltered ? <Button onClick={clear}>{t("parcels.filter.clear")}</Button> : null}
      </div>
      <div id={panelId} className={styles.panel} hidden={!isOpen}>
        <Field label={t("parcels.column.status")}>
          {(control) => (
            <Select
              {...control}
              mode="multiple"
              allowClear
              showSearch={false}
              placeholder={t("parcels.filter.anyStatus")}
              value={[...filters.statuses]}
              onChange={(statuses: string[]) => onFilter({ statuses })}
              options={STATUSES.map((value) => ({
                value,
                label: t(statusEntry("parcel", value).label),
              }))}
            />
          )}
        </Field>
        <fieldset className={styles.group}>
          <legend className={styles.legend}>{t("parcels.column.destination")}</legend>
          <Checkbox.Group
            value={[...filters.destinations]}
            onChange={(destinations) => onFilter({ destinations })}
            options={DESTINATIONS.map(({ value, label }) => ({ value, label: t(label) }))}
          />
        </fieldset>
        <Field label={t("parcels.filter.from")}>
          {(control) => (
            <Input
              {...control}
              type="date"
              value={filters.bookedFrom ?? ""}
              max={filters.bookedTo ?? undefined}
              onChange={(event) => onFilter({ bookedFrom: event.target.value || null })}
            />
          )}
        </Field>
        <Field label={t("parcels.filter.to")}>
          {(control) => (
            <Input
              {...control}
              type="date"
              value={filters.bookedTo ?? ""}
              min={filters.bookedFrom ?? undefined}
              onChange={(event) => onFilter({ bookedTo: event.target.value || null })}
            />
          )}
        </Field>
      </div>
    </section>
  );
}
