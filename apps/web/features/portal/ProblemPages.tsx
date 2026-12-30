"use client";

import { useRouter } from "next/navigation";
import { useMemo } from "react";

import type { ApiClient } from "../../lib/api/client";
import { problemFilterFrom, problemsHref } from "../problems/model";
import { ProblemList } from "../problems/ProblemList";
import { ProblemPage } from "../problems/ProblemPage";
import { problemsFor } from "./problemsFor";
import type { HeldOrganisation } from "../session/port";
import { StaffPage } from "./StaffPage";
import type { Workspace } from "./WorkspaceContext";

function usePort(api: ApiClient, organisation: HeldOrganisation, personId: string) {
  return useMemo(() => problemsFor(api, organisation, personId), [api, organisation, personId]);
}

function List({ api, organisation, personId, query }: Workspace & { query: object }) {
  const router = useRouter();
  return (
    <ProblemList
      port={usePort(api, organisation, personId)}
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

function One({ api, organisation, personId, problemId }: Workspace & { problemId: string }) {
  return (
    <ProblemPage
      key={problemId}
      port={usePort(api, organisation, personId)}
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
