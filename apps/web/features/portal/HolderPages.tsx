"use client";

import "../../lib/i18n/holders";

import { useRouter } from "next/navigation";
import { useMemo } from "react";

import { approvalHref } from "../../lib/navigation/staffPaths";
import { holdersAdapter } from "../holders/adapter";
import { CorrectHolder } from "../holders/CorrectHolder";
import { GiveToRider } from "../holders/GiveToRider";
import { StaffPage } from "./StaffPage";
import { storyReader } from "./storyReader";
import type { Workspace } from "./WorkspaceContext";

interface Props {
  parcelId: string;
}

function usePort({ api, organisation }: Workspace) {
  const { id: organisationId, permissions } = organisation;
  return useMemo(
    () =>
      holdersAdapter(api, {
        ...storyReader(permissions),
        organisationId,
        seesPlaces: permissions.includes("locations.read"),
      }),
    [api, organisationId, permissions],
  );
}

function Correct({ parcelId, ...workspace }: Workspace & Props) {
  const router = useRouter();
  return (
    <CorrectHolder
      key={parcelId}
      port={usePort(workspace)}
      parcelId={parcelId}
      onAsked={(approvalId) => router.replace(approvalHref(approvalId))}
    />
  );
}

export function CorrectHolderPage(props: Props) {
  return (
    <StaffPage page="parcels">{(workspace) => <Correct {...workspace} {...props} />}</StaffPage>
  );
}

function Give({ parcelId, ...workspace }: Workspace & Props) {
  return <GiveToRider key={parcelId} port={usePort(workspace)} parcelId={parcelId} />;
}

export function GiveToRiderPage(props: Props) {
  return <StaffPage page="parcels">{(workspace) => <Give {...workspace} {...props} />}</StaffPage>;
}
