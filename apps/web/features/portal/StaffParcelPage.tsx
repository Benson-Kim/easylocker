"use client";

import "../../lib/i18n/holders";

import { useMemo } from "react";

import { staffParcelAdapter } from "../staff-parcel/adapter";
import { StaffParcel } from "../staff-parcel/StaffParcel";
import { StaffPage } from "./StaffPage";
import { storyReader } from "./storyReader";
import type { Workspace } from "./WorkspaceContext";

interface Props {
  parcelId: string;
  approvalId: string | null;
}

function One({ api, organisation, ...props }: Workspace & Props) {
  const { permissions } = organisation;
  const port = useMemo(() => staffParcelAdapter(api, storyReader(permissions)), [api, permissions]);
  const { parcelId, approvalId } = props;
  return <StaffParcel key={parcelId} port={port} parcelId={parcelId} approvalId={approvalId} />;
}

export function StaffParcelPage(props: Props) {
  return <StaffPage page="parcels">{(workspace) => <One {...workspace} {...props} />}</StaffPage>;
}
