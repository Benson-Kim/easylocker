"use client";

import "../../lib/i18n/staff";

import { type ReactNode, useMemo } from "react";

import { StaffProvider } from "../../components/staff/StaffContext";
import type { PageId } from "../../lib/navigation/entries";
import { Permitted } from "./Permitted";
import { useWorkspace, type Workspace } from "./WorkspaceContext";

export interface StaffPageProps {
  page: PageId;
  children: (workspace: Workspace) => ReactNode;
}

/** A page of our own staff. Nothing in it is mounted, so nothing is asked, without the permission. */
export function StaffPage({ page, children }: StaffPageProps) {
  const workspace = useWorkspace();
  const { personId, organisation, online, onSynced, reloadSession } = workspace;
  const { permissions } = organisation;
  const staff = useMemo(
    () => ({ personId, permissions, online, onLoaded: onSynced, onRightsLost: reloadSession }),
    [personId, permissions, online, onSynced, reloadSession],
  );
  return (
    <Permitted page={page}>
      <StaffProvider value={staff}>{children(workspace)}</StaffProvider>
    </Permitted>
  );
}
