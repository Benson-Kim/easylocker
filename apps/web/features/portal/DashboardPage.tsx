"use client";

import { useMemo } from "react";

import { dashboardAdapter } from "../dashboard/adapter";
import { Dashboard } from "../dashboard/Dashboard";
import { StaffPage } from "./StaffPage";
import type { Workspace } from "./WorkspaceContext";

function One({ api, organisation, personId }: Workspace) {
  const { permissions } = organisation;
  const port = useMemo(
    () => dashboardAdapter(api, { personId, permissions }),
    [api, personId, permissions],
  );
  return <Dashboard port={port} />;
}

export function DashboardPage() {
  return <StaffPage page="dashboard">{(workspace) => <One {...workspace} />}</StaffPage>;
}
