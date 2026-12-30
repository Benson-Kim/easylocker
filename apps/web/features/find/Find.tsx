"use client";

import { ExclamationCircleOutlined, SearchOutlined, UserOutlined } from "@ant-design/icons";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";

import { Notice } from "../../components/Notice";
import { PageHeader } from "../../components/PageHeader";
import { useResolveHref } from "../../components/RouteLink";
import { SearchBox } from "../../components/SearchBox";
import { OffWhy } from "../../components/staff/OffWhy";
import { useStaff } from "../../components/staff/StaffContext";
import { type StaffColumn, StaffList, type StaffRow } from "../../components/staff/StaffList";
import styles from "../../components/staff/Staff.module.css";
import { StatusTag } from "../../components/StatusTag";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { formatTrackingNumber } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { parcelHref } from "../../lib/navigation/staffPaths";
import { usePaged } from "../../lib/usePaged";
import { describeDestination, noFilters } from "../parcels/model";
import type { ParcelListPort, ParcelSummary } from "../parcels/port";
import { whatWasTyped } from "./model";

export interface FindProps {
  port: ParcelListPort;
  /** Typed in the bar at the top of another page. It is never in the address. */
  asked?: string;
}

type Row = StaffRow & { parcel: ParcelSummary };

interface ResultsProps {
  port: ParcelListPort;
  search: string;
  box: React.ReactNode;
}

function Results({ port, search, box }: ResultsProps) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const router = useRouter();
  const resolve = useResolveHref();
  const { online, onLoaded } = useStaff();
  const kind = whatWasTyped(search);
  const load = useCallback(
    (cursor: string | null, signal: AbortSignal) =>
      port.load({ ...noFilters, search }, cursor, signal),
    [port, search],
  );
  const list = usePaged({ load, online, onLoaded });
  const { state } = list;
  const parcels = state.kind === "ready" ? state.value.parcels : [];
  const only = kind === "tracking" && parcels.length === 1 ? parcels[0] : undefined;
  const straightTo = only ? resolve(parcelHref(only.id)) : null;
  useEffect(() => {
    if (straightTo) router.replace(straightTo);
  }, [router, straightTo]);

  const columns = useMemo<StaffColumn<Row>[]>(
    () => [
      {
        key: "recipient",
        title: t("find.column.recipient"),
        cell: ({ parcel }) => parcel.recipientName,
      },
      {
        key: "where",
        title: t("find.column.where"),
        cell: ({ parcel }) => describeDestination(parcel.destination, messages),
      },
      {
        key: "booked",
        title: t("find.column.booked"),
        cell: ({ parcel }) => format.date(parcel.bookedAt),
      },
      {
        key: "now",
        title: t("find.column.now"),
        isPlain: true,
        cell: ({ parcel }) => <StatusTag domain="parcel" code={parcel.status} />,
      },
    ],
    [t, messages, format],
  );
  const nothing = kind === "tracking" ? "tracking" : "other";
  return (
    <StaffList
      title={t("nav.find")}
      first={t("find.column.parcel")}
      list={list}
      rows={parcels.map((parcel) => ({
        key: parcel.id,
        href: parcelHref(parcel.id),
        title: formatTrackingNumber(parcel.trackingNumber),
        parcel,
      }))}
      columns={columns}
      controls={
        <>
          {box}
          {kind === "phone" && parcels.length > 0 ? (
            <Notice
              tone="attention"
              Icon={UserOutlined}
              title={t("find.phone.title")}
              body={t("find.phone.body")}
            />
          ) : null}
        </>
      }
      nothing={{
        Icon: SearchOutlined,
        title: t(`find.nothing.${nothing}.title`),
        body: t(`find.nothing.${nothing}.body`),
      }}
    />
  );
}

export function Find({ port, asked = "" }: FindProps) {
  const { t } = useLanguage();
  const { online } = useStaff();
  const [text, setText] = useState(asked);
  const [search, setSearch] = useState(asked.trim());
  const box = (
    <div className={styles.stack}>
      <SearchBox
        label={t("find.label")}
        placeholder=""
        value={text}
        isDisabled={!online}
        onChange={setText}
        onFind={() => setSearch(text.trim())}
      />
      <p className={styles.quiet}>{t("find.hint")}</p>
    </div>
  );
  const isMistyped = search !== "" && whatWasTyped(search) === "mistyped";
  if (search !== "" && !isMistyped) {
    return <Results key={search} port={port} search={search} box={box} />;
  }
  return (
    <>
      <PageHeader title={t("nav.find")} />
      {box}
      <div role="status">
        {isMistyped ? (
          <Notice
            tone="attention"
            Icon={ExclamationCircleOutlined}
            title={t("find.mistyped.title")}
            body={t("find.mistyped.body")}
          />
        ) : null}
      </div>
      <OffWhy>{t("find.recorded")}</OffWhy>
      <OffWhy>{t("find.not")}</OffWhy>
    </>
  );
}
