"use client";

import { EnvironmentOutlined } from "@ant-design/icons";
import { Select } from "antd";
import { useCallback, useMemo } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { Field } from "../../components/Field";
import { useStaff } from "../../components/staff/StaffContext";
import { type StaffColumn, StaffList, type StaffRow } from "../../components/staff/StaffList";
import styles from "../../components/staff/Staff.module.css";
import { agoWords } from "../../components/staff/words";
import { StatusTag } from "../../components/StatusTag";
import { useNow } from "../../lib/clock/ClockProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { placeHref } from "../../lib/navigation/staffPaths";
import { usePaged } from "../../lib/usePaged";
import { type Place, PLACE_KINDS, PLACE_STATUSES, type PlaceFilter, type PlacesPort } from "./port";

export interface PlaceListProps {
  port: PlacesPort;
  filter: PlaceFilter;
  onFilter: (filter: PlaceFilter) => void;
}

type Row = StaffRow & { place: Place };
const ANY = "any";

export function PlaceList({ port, filter, onFilter }: PlaceListProps) {
  const messages = useLanguage();
  const { t } = messages;
  const { online, onLoaded, may } = useStaff();
  const now = useNow();
  const { status, kind } = filter;
  const load = useCallback(
    (cursor: string | null, signal: AbortSignal) => port.list({ status, kind }, cursor, signal),
    [port, status, kind],
  );
  const list = usePaged({ load, online, onLoaded });
  const places = list.state.kind === "ready" ? list.state.value.places : [];
  const columns = useMemo<StaffColumn<Row>[]>(
    () => [
      { key: "kind", title: t("places.kind"), cell: ({ place }) => t(`places.kind.${place.kind}`) },
      { key: "area", title: t("places.area"), cell: ({ place }) => place.area },
      { key: "short", title: t("places.short"), cell: ({ place }) => place.shortName },
      {
        key: "heard",
        title: t("problem.device.heard"),
        cell: ({ place }) =>
          place.lastHeardAt === null
            ? t("staff.never")
            : agoWords(place.lastHeardAt, now, messages),
      },
      {
        key: "status",
        title: t("places.status"),
        isPlain: true,
        cell: ({ place }) => <StatusTag domain="location" code={place.status.toUpperCase()} />,
      },
    ],
    [t, messages, now],
  );
  return (
    <StaffList
      title={t("nav.places")}
      first={t("places.place")}
      list={list}
      rows={places.map((place) => ({
        key: place.id,
        href: placeHref(place.id),
        title: place.name,
        place,
      }))}
      columns={columns}
      action={
        may("locations.manage") ? (
          <ButtonLink type="primary" href="/places/new">
            {t("places.add")}
          </ButtonLink>
        ) : undefined
      }
      controls={
        <div className={styles.pair}>
          <Field label={t("places.status")}>
            {(control) => (
              <Select<string>
                {...control}
                value={status ?? ANY}
                disabled={!online}
                onChange={(next) =>
                  onFilter({ kind, status: PLACE_STATUSES.find((one) => one === next) ?? null })
                }
                options={[
                  { value: ANY, label: t("places.any") },
                  ...PLACE_STATUSES.map((value) => ({
                    value,
                    label: t(`places.status.${value}`),
                  })),
                ]}
              />
            )}
          </Field>
          <Field label={t("places.kind")}>
            {(control) => (
              <Select<string>
                {...control}
                value={kind ?? ANY}
                disabled={!online}
                onChange={(next) =>
                  onFilter({ status, kind: PLACE_KINDS.find((one) => one === next) ?? null })
                }
                options={[
                  { value: ANY, label: t("places.any") },
                  ...PLACE_KINDS.map((value) => ({ value, label: t(`places.kind.${value}`) })),
                ]}
              />
            )}
          </Field>
        </div>
      }
      nothing={{
        Icon: EnvironmentOutlined,
        title: t("places.empty.title"),
        body: t("places.empty.body"),
      }}
    />
  );
}
