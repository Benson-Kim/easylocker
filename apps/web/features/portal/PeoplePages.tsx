"use client";

import "../../lib/i18n/people";

import { useRouter } from "next/navigation";
import { useMemo } from "react";

import { recordId, staffRequestHref } from "../../lib/navigation/staffPaths";
import { peopleAdapter } from "../people/adapter";
import { AddPerson } from "../people/AddPerson";
import { ChangeRole } from "../people/ChangeRole";
import { peopleFilterFrom, peopleHref } from "../people/model";
import { PeopleList } from "../people/PeopleList";
import { PersonPage } from "../people/PersonPage";
import { StaffPage } from "./StaffPage";
import type { Workspace } from "./WorkspaceContext";

function usePort({ api, organisation, personId }: Workspace) {
  const { id: organisationId, permissions } = organisation;
  const managesStaff = permissions.includes("staff.manage");
  return useMemo(
    () => peopleAdapter(api, { organisationId, personId, managesStaff }),
    [api, organisationId, personId, managesStaff],
  );
}

/** To the request that waits now, or to those who were invited when nobody had to agree. */
function useOnAsked() {
  const router = useRouter();
  return (requestId: string | null) =>
    router.replace(
      requestId ? staffRequestHref(requestId) : peopleHref({ view: "invited", role: null }),
    );
}

interface ListQuery {
  query: Record<string, unknown>;
}

function List({ query, ...workspace }: Workspace & ListQuery) {
  const router = useRouter();
  return (
    <PeopleList
      port={usePort(workspace)}
      filter={peopleFilterFrom(query)}
      onFilter={(filter) => router.replace(peopleHref(filter))}
    />
  );
}

export function UsersPage(props: ListQuery) {
  return <StaffPage page="users">{(workspace) => <List {...workspace} {...props} />}</StaffPage>;
}

function Add(workspace: Workspace) {
  return <AddPerson port={usePort(workspace)} onAsked={useOnAsked()} />;
}

export function AddPersonPage() {
  return <StaffPage page="users">{(workspace) => <Add {...workspace} />}</StaffPage>;
}

interface ShownPerson {
  shownId: string;
}

function One({ shownId, ...workspace }: Workspace & ShownPerson) {
  return <PersonPage key={shownId} port={usePort(workspace)} personId={shownId} />;
}

export function OnePersonPage(props: ShownPerson) {
  return <StaffPage page="users">{(workspace) => <One {...workspace} {...props} />}</StaffPage>;
}

interface Instead {
  instead: unknown;
}

function Change({ shownId, instead, ...workspace }: Workspace & ShownPerson & Instead) {
  return (
    <ChangeRole
      port={usePort(workspace)}
      personId={shownId}
      insteadId={recordId(instead)}
      onAsked={useOnAsked()}
    />
  );
}

export function PersonRolePage(props: ShownPerson & Instead) {
  return <StaffPage page="users">{(workspace) => <Change {...workspace} {...props} />}</StaffPage>;
}
