"use client";

import { Checkbox, Input } from "antd";
import { lazy, Suspense } from "react";

import { Field } from "../../components/Field";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { MessageKey } from "../../lib/i18n/translate";
import { statusCodes, statusEntry } from "../../lib/status/registry";
import { isTurnedRound } from "./model";
import styles from "./ParcelFilterBar.module.css";
import type { DestinationFilter, ParcelFilters } from "./port";
import type SelectMany from "./SelectMany";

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

interface ManyProps<Value extends string> {
  title: string;
  /** Shown while none is chosen, where the choices are out of sight. */
  placeholder: string;
  chosen: readonly Value[];
  options: { value: Value; label: string }[];
  isDisabled: boolean;
  isCompact: boolean;
  onChoose: (chosen: Value[]) => void;
}

/** Only wide screens have it, so a phone never downloads it. */
const LaterSelect = lazy(() => import("./SelectMany")) as unknown as typeof SelectMany;

/**
 * A list that opens, or on a phone a box for every choice: nothing opens over the sheet there, and
 * a screen reader finds each one.
 */
function Many<Value extends string>(props: ManyProps<Value>) {
  const { title, chosen, options, isDisabled, isCompact, onChoose } = props;
  if (isCompact) {
    return (
      <Field label={title}>
        {(control) => (
          <Suspense fallback={<Input id={control.id} disabled />}>
            <LaterSelect<Value> {...props} control={control} />
          </Suspense>
        )}
      </Field>
    );
  }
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
      <Many
        title={t("parcels.column.status")}
        placeholder={t("parcels.filter.anyStatus")}
        chosen={filters.statuses}
        options={statuses}
        isDisabled={isDisabled}
        isCompact={isCompact}
        onChoose={(chosen) => onFilter({ statuses: chosen })}
      />
      <Many
        title={t("parcels.column.destination")}
        placeholder={t("parcels.filter.anyPlace")}
        chosen={filters.destinations}
        options={destinations}
        isDisabled={isDisabled}
        isCompact={isCompact}
        onChoose={(chosen) => onFilter({ destinations: chosen })}
      />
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
      <Field
        label={t("parcels.filter.to")}
        problem={isTurnedRound(filters) ? t("parcels.turnedRound.field") : null}
      >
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
