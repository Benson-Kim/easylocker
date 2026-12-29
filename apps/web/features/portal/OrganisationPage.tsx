"use client";

import { Organisation } from "../organisation/Organisation";
import { TillSection } from "../till/TillSection";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function OrganisationPage() {
  const { organisation, organisationDetails, till, online } = useWorkspace();
  return (
    <Permitted page="organisation">
      <Organisation
        port={organisationDetails}
        organisationId={organisation.id}
        online={online}
        till={<TillSection port={till} />}
      />
    </Permitted>
  );
}
