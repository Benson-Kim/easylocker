"use client";

import "../../lib/i18n/corrections";
import "../../lib/i18n/people";

import { useRouter } from "next/navigation";
import { useMemo } from "react";

import type { ApiClient } from "../../lib/api/client";
import { approvalsAdapter } from "../approvals/adapter";
import { ApprovalList } from "../approvals/ApprovalList";
import { ApprovalPage } from "../approvals/ApprovalPage";
import { groupsFor, requestFilterFrom, requestsHref } from "../approvals/model";
import type { RequestGroup } from "../approvals/port";
import { StaffPage } from "./StaffPage";
import { problemsFor } from "./problemsFor";
import { storyReader } from "./storyReader";
import type { Workspace } from "./WorkspaceContext";

const usePort = (
  api: ApiClient,
  permissions: readonly string[],
  organisationId: string,
  personId: string,
) =>
  useMemo(
    () =>
      approvalsAdapter(
        api,
        storyReader(permissions),
        problemsFor(api, { id: organisationId, permissions }, personId),
        {
          seesStaff: permissions.includes("staff.approve"),
          organisationId,
        },
      ),
    [api, permissions, organisationId, personId],
  );

function List({
  api,
  organisation,
  personId,
  query,
}: Workspace & { query: Record<string, unknown> }) {
  const router = useRouter();
  const { permissions } = organisation;
  const groups = groupsFor(permissions);
  return (
    <ApprovalList
      port={usePort(api, permissions, organisation.id, personId)}
      groups={groups}
      filter={requestFilterFrom(query, groups)}
      onFilter={(filter) => router.replace(requestsHref(filter))}
    />
  );
}

export function ApprovalsPage({ query }: { query: Record<string, unknown> }) {
  return (
    <StaffPage page="approvals">{(workspace) => <List {...workspace} query={query} />}</StaffPage>
  );
}

interface OneProps {
  group: RequestGroup;
  requestId: string;
}

function One({ api, organisation, personId, group, requestId }: Workspace & OneProps) {
  return (
    <ApprovalPage
      key={requestId}
      port={usePort(api, organisation.permissions, organisation.id, personId)}
      group={group}
      requestId={requestId}
    />
  );
}

export function OneApprovalPage(props: OneProps) {
  return <StaffPage page="approvals">{(workspace) => <One {...workspace} {...props} />}</StaffPage>;
}
