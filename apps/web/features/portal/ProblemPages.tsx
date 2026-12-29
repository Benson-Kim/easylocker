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

function usePort(api: ApiClient, organisation: HeldOrganisation) {
  return useMemo(() => problemsFor(api, organisation), [api, organisation]);
}

function List({ api, organisation, query }: Workspace & { query: object }) {
  const router = useRouter();
  return (
    <ProblemList
      port={usePort(api, organisation)}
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
  return <ProblemPage key={problemId} port={usePort(api, organisation)} problemId={problemId} />;
}

export function OneProblemPage({ problemId }: { problemId: string }) {
  return (
    <StaffPage page="problems">
      {(workspace) => <One {...workspace} problemId={problemId} />}
    </StaffPage>
  );
}
