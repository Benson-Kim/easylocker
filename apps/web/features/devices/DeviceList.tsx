"use client";

import { MobileOutlined } from "@ant-design/icons";
import { Select } from "antd";
import { useCallback, useMemo } from "react";

import { Field } from "../../components/Field";
import { useStaff } from "../../components/staff/StaffContext";
import { type StaffColumn, StaffList, type StaffRow } from "../../components/staff/StaffList";
import styles from "../../components/staff/Staff.module.css";
import { agoWords } from "../../components/staff/words";
import { useNow } from "../../lib/clock/ClockProvider";
import "../../lib/i18n/deviceWords";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { deviceHref } from "../../lib/navigation/staffPaths";
import { usePaged } from "../../lib/usePaged";
import { DeviceTag } from "./DeviceTag";
import { deviceName, whatToKnow, whoseWords } from "./model";
import {
  DEVICE_KINDS,
  DEVICE_VIEWS,
  type Device,
  type DeviceFilter,
  type DevicesPort,
} from "./port";

export interface DeviceListProps {
  port: DevicesPort;
  filter: DeviceFilter;
  onFilter: (filter: DeviceFilter) => void;
}

type Row = StaffRow & { device: Device };
const ANY = "any";

export function DeviceList({ port, filter, onFilter }: DeviceListProps) {
  const messages = useLanguage();
  const { t } = messages;
  const { online, onLoaded, isMe } = useStaff();
  const now = useNow();
  const { show, kind } = filter;
  const load = useCallback(
    (cursor: string | null, signal: AbortSignal) => port.list({ show, kind }, cursor, signal),
    [port, show, kind],
  );
  const list = usePaged({ load, online, onLoaded });
  const devices = list.state.kind === "ready" ? list.state.value.devices : [];
  const columns = useMemo<StaffColumn<Row>[]>(
    () => [
      {
        key: "who",
        title: t("devices.who"),
        cell: ({ device }) => whoseWords(device, isMe, messages),
      },
      {
        key: "know",
        title: t("devices.know"),
        cell: ({ device }) => whatToKnow(device, now, messages),
      },
      {
        key: "heard",
        title: t("problem.device.heard"),
        cell: ({ device }) =>
          device.lastHeardAt === null
            ? t("staff.never")
            : agoWords(device.lastHeardAt, now, messages),
      },
      {
        key: "version",
        title: t("devices.version"),
        cell: ({ device }) => device.appVersion ?? t("staff.notKnown"),
      },
      {
        key: "status",
        title: t("places.status"),
        isPlain: true,
        cell: ({ device }) => <DeviceTag status={device.status} />,
      },
    ],
    [t, messages, now, isMe],
  );
  return (
    <StaffList
      title={t("nav.devices")}
      first={t("devices.device")}
      list={list}
      rows={devices.map((device) => ({
        key: device.id,
        href: deviceHref(device.id),
        title: deviceName(device, messages),
        device,
      }))}
      columns={columns}
      controls={
        <div className={styles.pair}>
          <Field label={t("devices.show")}>
            {(control) => (
              <Select<string>
                {...control}
                value={show ?? ANY}
                disabled={!online}
                onChange={(next) =>
                  onFilter({ kind, show: DEVICE_VIEWS.find((one) => one === next) ?? null })
                }
                options={[ANY, ...DEVICE_VIEWS].map((value) => ({
                  value,
                  label: t(`devices.show.${value as typeof ANY | (typeof DEVICE_VIEWS)[number]}`),
                }))}
              />
            )}
          </Field>
          <Field label={t("devices.kind")}>
            {(control) => (
              <Select<string>
                {...control}
                value={kind ?? ANY}
                disabled={!online}
                onChange={(next) =>
                  onFilter({ show, kind: DEVICE_KINDS.find((one) => one === next) ?? null })
                }
                options={[
                  { value: ANY, label: t("devices.kind.any") },
                  ...DEVICE_KINDS.map((value) => ({ value, label: t(`device.kind.${value}`) })),
                ]}
              />
            )}
          </Field>
        </div>
      }
      nothing={{
        Icon: MobileOutlined,
        title: t("devices.empty.title"),
        body: t("devices.empty.body"),
      }}
    />
  );
}
