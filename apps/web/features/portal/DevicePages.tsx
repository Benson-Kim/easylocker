"use client";

import { useRouter } from "next/navigation";
import { useMemo } from "react";

import type { ApiClient } from "../../lib/api/client";
import { devicesAdapter } from "../devices/adapter";
import { DeviceList } from "../devices/DeviceList";
import { DevicePage } from "../devices/DevicePage";
import { deviceFilterFrom, devicesHref } from "../devices/model";
import { StaffPage } from "./StaffPage";
import type { Workspace } from "./WorkspaceContext";

function usePort(api: ApiClient, permissions: readonly string[]) {
  const seesPlaces = permissions.includes("locations.read");
  const seesProblems = permissions.includes("custody_exceptions.read");
  return useMemo(
    () => devicesAdapter(api, { seesPlaces, seesProblems }),
    [api, seesPlaces, seesProblems],
  );
}

function List({ api, organisation, query }: Workspace & { query: Record<string, unknown> }) {
  const router = useRouter();
  return (
    <DeviceList
      port={usePort(api, organisation.permissions)}
      filter={deviceFilterFrom(query)}
      onFilter={(filter) => router.replace(devicesHref(filter))}
    />
  );
}

export function DevicesPage({ query }: { query: Record<string, unknown> }) {
  return (
    <StaffPage page="devices">{(workspace) => <List {...workspace} query={query} />}</StaffPage>
  );
}

function One({ api, organisation, deviceId }: Workspace & { deviceId: string }) {
  const port = usePort(api, organisation.permissions);
  return <DevicePage key={deviceId} port={port} deviceId={deviceId} />;
}

export function OneDevicePage({ deviceId }: { deviceId: string }) {
  return (
    <StaffPage page="devices">
      {(workspace) => <One {...workspace} deviceId={deviceId} />}
    </StaffPage>
  );
}
