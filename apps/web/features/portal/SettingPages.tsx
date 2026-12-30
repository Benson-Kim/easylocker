"use client";

import { useMemo } from "react";

import type { ApiClient } from "../../lib/api/client";
import { recordId } from "../../lib/navigation/staffPaths";
import { settingsAdapter } from "../settings/adapter";
import { SettingPage } from "../settings/SettingPage";
import { SettingsList } from "../settings/SettingsList";
import { StaffPage } from "./StaffPage";
import type { Workspace } from "./WorkspaceContext";

function usePort(api: ApiClient, permissions: readonly string[]) {
  const seesPlaces = permissions.includes("locations.read");
  return useMemo(() => settingsAdapter(api, { seesPlaces }), [api, seesPlaces]);
}

function List({ api, organisation, place }: Workspace & { place: unknown }) {
  const placeId = recordId(place);
  const port = usePort(api, organisation.permissions);
  return <SettingsList key={placeId} port={port} placeId={placeId} />;
}

export function SettingsPage({ place }: { place: unknown }) {
  return (
    <StaffPage page="settings">{(workspace) => <List {...workspace} place={place} />}</StaffPage>
  );
}

interface OneProps {
  name: string;
  place: unknown;
}

function One({ api, organisation, name, place }: Workspace & OneProps) {
  const placeId = recordId(place);
  const port = usePort(api, organisation.permissions);
  return <SettingPage key={`${name} ${placeId}`} port={port} name={name} placeId={placeId} />;
}

export function OneSettingPage(props: OneProps) {
  return <StaffPage page="settings">{(workspace) => <One {...workspace} {...props} />}</StaffPage>;
}
