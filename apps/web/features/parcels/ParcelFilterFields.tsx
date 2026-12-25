"use client";

import { Checkbox, Input, Select } from "antd";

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

export interface ParcelFilterFieldsProps {
  filters: ParcelFilters;
  onFilter: (change: Partial<ParcelFilters>) => void;
  isDisabled: boolean;
  /** Side by side, where a list of boxes would take too much room. */
  isCompact: boolean;
}

export function ParcelFilterFields(props: ParcelFilterFieldsProps) {
  const { filters, onFilter, isDisabled, isCompact } = props;
  const { t } = useLanguage();
  const destinations = DESTINATIONS.map(({ value, label }) => ({ value, label: t(label) }));
  return (
    <>
      <Field label={t("parcels.column.status")}>
        {(control) => (
          <Select
            {...control}
            mode="multiple"
            allowClear
            maxTagCount="responsive"
            showSearch={false}
            disabled={isDisabled}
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
      {isCompact ? (
        <Field label={t("parcels.column.destination")}>
          {(control) => (
            <Select
              {...control}
              mode="multiple"
              allowClear
              maxTagCount="responsive"
              showSearch={false}
              disabled={isDisabled}
              placeholder={t("parcels.filter.anyPlace")}
              value={[...filters.destinations]}
              onChange={(chosen: DestinationFilter[]) => onFilter({ destinations: chosen })}
              options={destinations}
            />
          )}
        </Field>
      ) : (
        <fieldset className={styles.group}>
          <legend className={styles.legend}>{t("parcels.column.destination")}</legend>
          <Checkbox.Group
            disabled={isDisabled}
            value={[...filters.destinations]}
            onChange={(chosen) => onFilter({ destinations: chosen })}
            options={destinations}
          />
        </fieldset>
      )}
      <Field label={t("parcels.filter.from")}>
        {(control) => (
          <Input
            {...control}
            type="date"
            disabled={isDisabled}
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
            disabled={isDisabled}
            value={filters.bookedTo ?? ""}
            min={filters.bookedFrom ?? undefined}
            onChange={(event) => onFilter({ bookedTo: event.target.value || null })}
          />
        )}
      </Field>
    </>
  );
}
