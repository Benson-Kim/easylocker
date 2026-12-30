"use client";

import { useRouter } from "next/navigation";
import { useMemo } from "react";

import type { ApiClient } from "../../lib/api/client";
import { sellersAdapter } from "../sellers/adapter";
import { SELLER_STATUSES } from "../sellers/port";
import { SellerList } from "../sellers/SellerList";
import { SellerPage } from "../sellers/SellerPage";
import { StaffPage } from "./StaffPage";
import type { Workspace } from "./WorkspaceContext";

function usePort(api: ApiClient, permissions: readonly string[]) {
  const seesLimits = permissions.includes("seller_limits.manage");
  return useMemo(() => sellersAdapter(api, { seesLimits }), [api, seesLimits]);
}

function List({ api, organisation, show }: Workspace & { show: unknown }) {
  const router = useRouter();
  return (
    <SellerList
      port={usePort(api, organisation.permissions)}
      status={SELLER_STATUSES.find((one) => one === show) ?? "pending"}
      onStatus={(next) => router.replace(next === "pending" ? "/sellers" : `/sellers?show=${next}`)}
    />
  );
}

export function SellersPage({ show }: { show: unknown }) {
  return <StaffPage page="sellers">{(workspace) => <List {...workspace} show={show} />}</StaffPage>;
}

function One({ api, organisation, sellerId }: Workspace & { sellerId: string }) {
  return (
    <SellerPage key={sellerId} port={usePort(api, organisation.permissions)} sellerId={sellerId} />
  );
}

export function OneSellerPage({ sellerId }: { sellerId: string }) {
  return (
    <StaffPage page="sellers">
      {(workspace) => <One {...workspace} sellerId={sellerId} />}
    </StaffPage>
  );
}
