"use client";

import { useRouter } from "next/navigation";
import { useMemo } from "react";

import type { ApiClient } from "../../lib/api/client";
import { problemsAdapter } from "../problems/adapter";
import { problemFilterFrom, problemsHref } from "../problems/model";
import { ProblemList } from "../problems/ProblemList";
import { ProblemPage } from "../problems/ProblemPage";
import { StaffPage } from "./StaffPage";
import type { Workspace } from "./WorkspaceContext";

function usePort(api: ApiClient, permissions: readonly string[]) {
  return useMemo(
    () =>
      problemsAdapter(api, {
        seesParcels: permissions.includes("parcels.read"),
        seesDevices: permissions.includes("devices.read"),
        seesPlaces: permissions.includes("locations.read"),
      }),
    [api, permissions],
  );
}

function List({ api, organisation, query }: Workspace & { query: object }) {
  const router = useRouter();
  return (
    <ProblemList
      port={usePort(api, organisation.permissions)}
      filter={problemFilterFrom(query)}
      onFilter={(filter) => router.replace(problemsHref(filter))}
    />
  );
}

export function ProblemsPage({ query }: { query: Record<string, unknown> }) {
  return (
    <StaffPage page="problems">{(workspace) => <List {...workspace} query={query} />}</StaffPage>
  );
}

function One({ api, organisation, problemId }: Workspace & { problemId: string }) {
  return (
    <ProblemPage
      key={problemId}
      port={usePort(api, organisation.permissions)}
      problemId={problemId}
    />
  );
}

export function OneProblemPage({ problemId }: { problemId: string }) {
  return (
    <StaffPage page="problems">
      {(workspace) => <One {...workspace} problemId={problemId} />}
    </StaffPage>
  );
}
