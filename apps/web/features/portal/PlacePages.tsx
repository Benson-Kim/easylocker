"use client";

import { useRouter } from "next/navigation";
import { useMemo } from "react";

import type { ApiClient } from "../../lib/api/client";
import { placeHref } from "../../lib/navigation/staffPaths";
import { AddPlace } from "../places/AddPlace";
import { placesAdapter } from "../places/adapter";
import { HoursPage } from "../places/HoursPage";
import { placeFilterFrom, placesHref } from "../places/model";
import { PlaceList } from "../places/PlaceList";
import { PlacePage } from "../places/PlacePage";
import { TermsPage } from "../places/TermsPage";
import { NoPart } from "./NoPart";
import { StaffPage } from "./StaffPage";
import type { Workspace } from "./WorkspaceContext";

function usePort(api: ApiClient, permissions: readonly string[]) {
  const seesRequests = permissions.includes("locations.activate");
  return useMemo(() => placesAdapter(api, { seesRequests }), [api, seesRequests]);
}

function List({ api, organisation, query }: Workspace & { query: Record<string, unknown> }) {
  const router = useRouter();
  return (
    <PlaceList
      port={usePort(api, organisation.permissions)}
      filter={placeFilterFrom(query)}
      onFilter={(filter) => router.replace(placesHref(filter))}
    />
  );
}

export function PlacesPage({ query }: { query: Record<string, unknown> }) {
  return (
    <StaffPage page="places">{(workspace) => <List {...workspace} query={query} />}</StaffPage>
  );
}

const views = {
  one: { Page: PlacePage, needs: "locations.read" },
  hours: { Page: HoursPage, needs: "locations.manage" },
  terms: { Page: TermsPage, needs: "point_terms.manage" },
} as const;
interface OneProps {
  placeId: string;
  view: keyof typeof views;
}

function One({ api, organisation, placeId, view }: Workspace & OneProps) {
  const { permissions } = organisation;
  const port = usePort(api, permissions);
  const { Page, needs } = views[view];
  if (!permissions.includes(needs)) return <NoPart back={placeHref(placeId)} />;
  return <Page key={placeId} port={port} placeId={placeId} />;
}

export function OnePlacePage(props: OneProps) {
  return <StaffPage page="places">{(workspace) => <One {...workspace} {...props} />}</StaffPage>;
}

function Add({ api, organisation }: Workspace) {
  const router = useRouter();
  const port = usePort(api, organisation.permissions);
  if (!organisation.permissions.includes("locations.manage")) return <NoPart back="/places" />;
  return (
    <AddPlace
      port={port}
      owner={organisation.name}
      onAdded={(placeId) => router.replace(placeHref(placeId))}
    />
  );
}

export function AddPlacePage() {
  return <StaffPage page="places">{(workspace) => <Add {...workspace} />}</StaffPage>;
}
