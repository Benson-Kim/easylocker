"use client";

import { CheckCircleOutlined } from "@ant-design/icons";
import { useCallback, useMemo } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { Chips } from "../../components/staff/Chips";
import { useStaff } from "../../components/staff/StaffContext";
import { type StaffColumn, StaffList, type StaffRow } from "../../components/staff/StaffList";
import { agoWords } from "../../components/staff/words";
import { useNow } from "../../lib/clock/ClockProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { sellerHref } from "../../lib/navigation/staffPaths";
import { usePaged } from "../../lib/usePaged";
import { type Seller, SELLER_STATUSES, type SellersPort, type SellerStatus } from "./port";
import { SellerTag } from "./SellerTag";

export interface SellerListProps {
  port: SellersPort;
  status: SellerStatus;
  onStatus: (status: SellerStatus) => void;
}

type Row = StaffRow & { seller: Seller };

export function SellerList({ port, status, onStatus }: SellerListProps) {
  const messages = useLanguage();
  const { t } = messages;
  const { online, onLoaded } = useStaff();
  const now = useNow();
  const load = useCallback(
    (cursor: string | null, signal: AbortSignal) => port.list(status, cursor, signal),
    [port, status],
  );
  const list = usePaged({ load, online, onLoaded });
  const { state, paging } = list;
  const sellers = state.kind === "ready" ? state.value.sellers : [];
  const [first] = sellers;
  const columns = useMemo<StaffColumn<Row>[]>(
    () => [
      {
        key: "who",
        title: t("sellers.column.who"),
        cell: ({ seller }) => t(seller.isBusiness ? "sellers.business" : "sellers.individual"),
      },
      { key: "short", title: t("sellers.column.short"), cell: ({ seller }) => seller.shortName },
      {
        key: "registered",
        title: t("sellers.column.registered"),
        cell: ({ seller }) => agoWords(seller.registeredAt, now, messages),
      },
      {
        key: "status",
        title: t("sellers.column.now"),
        isPlain: true,
        cell: ({ seller }) => <SellerTag status={seller.status} />,
      },
    ],
    [t, messages, now],
  );
  return (
    <StaffList
      title={t("nav.sellers")}
      first={t("sellers.column.seller")}
      intro={t(status === "pending" ? "sellers.intro.pending" : "sellers.intro")}
      list={list}
      rows={sellers.map((seller) => ({
        key: seller.id,
        href: sellerHref(seller.id),
        title: seller.name,
        seller,
      }))}
      columns={columns}
      action={
        first && status === "pending" && paging.page === 1 ? (
          <ButtonLink type="primary" href={sellerHref(first.id)}>
            {t("sellers.first")}
          </ButtonLink>
        ) : undefined
      }
      controls={
        <Chips
          label={t("sellers.view")}
          value={status}
          options={SELLER_STATUSES.map((value) => ({
            value,
            label: t(`sellers.status.${value}`),
          }))}
          isDisabled={!online}
          onChange={onStatus}
        />
      }
      nothing={{
        Icon: CheckCircleOutlined,
        title: t("sellers.empty.title"),
        body: t(status === "pending" ? "sellers.empty.pending" : "sellers.empty.body"),
      }}
    />
  );
}
