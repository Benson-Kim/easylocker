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

interface BoxesProps<Value extends string> {
  title: string;
  chosen: readonly Value[];
  options: { value: Value; label: string }[];
  isDisabled: boolean;
  onChoose: (chosen: Value[]) => void;
}

/** Every choice is on the page, so nothing opens over the sheet and a screen reader finds each. */
function Boxes<Value extends string>(props: BoxesProps<Value>) {
  const { title, chosen, options, isDisabled, onChoose } = props;
  return (
    <fieldset className={styles.group}>
      <legend className={styles.legend}>{title}</legend>
      <Checkbox.Group<Value>
        className={styles.boxes ?? ""}
        disabled={isDisabled}
        value={[...chosen]}
        onChange={onChoose}
        options={options}
      />
    </fieldset>
  );
}

export function ParcelFilterFields(props: ParcelFilterFieldsProps) {
  const { filters, onFilter, isDisabled, isCompact } = props;
  const { t } = useLanguage();
  const statuses = STATUSES.map((value) => ({
    value,
    label: t(statusEntry("parcel", value).label),
  }));
  const destinations = DESTINATIONS.map(({ value, label }) => ({ value, label: t(label) }));
  return (
    <>
      {isCompact ? (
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
              onChange={(chosen: string[]) => onFilter({ statuses: chosen })}
              options={statuses}
            />
          )}
        </Field>
      ) : (
        <Boxes
          title={t("parcels.column.status")}
          chosen={filters.statuses}
          options={statuses}
          isDisabled={isDisabled}
          onChoose={(chosen) => onFilter({ statuses: chosen })}
        />
      )}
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
        <Boxes
          title={t("parcels.column.destination")}
          chosen={filters.destinations}
          options={destinations}
          isDisabled={isDisabled}
          onChoose={(chosen) => onFilter({ destinations: chosen })}
        />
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
