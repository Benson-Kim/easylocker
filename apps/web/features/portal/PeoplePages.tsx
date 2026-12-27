"use client";

import "../../lib/i18n/people";

import { useMemo } from "react";

import { peopleAdapter } from "../people/adapter";
import { PeopleList } from "../people/PeopleList";
import { PersonPage } from "../people/PersonPage";
import { StaffPage } from "./StaffPage";
import type { Workspace } from "./WorkspaceContext";

function usePort({ api, organisation }: Workspace) {
  const { id: organisationId, permissions } = organisation;
  const managesStaff = permissions.includes("staff.manage");
  return useMemo(
    () => peopleAdapter(api, { organisationId, managesStaff }),
    [api, organisationId, managesStaff],
  );
}

function List(workspace: Workspace) {
  return <PeopleList port={usePort(workspace)} />;
}

export function UsersPage() {
  return <StaffPage page="users">{(workspace) => <List {...workspace} />}</StaffPage>;
}

function One({ shownId, ...workspace }: Workspace & { shownId: string }) {
  return <PersonPage key={shownId} port={usePort(workspace)} personId={shownId} />;
}

export function OnePersonPage({ id }: { id: string }) {
  return <StaffPage page="users">{(workspace) => <One {...workspace} shownId={id} />}</StaffPage>;
}
