"use client";

import { useEffect, useState } from "react";

import { Organisation } from "../organisation/Organisation";
import { TillSection } from "../till/TillSection";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function OrganisationPage() {
  const { organisation, organisationDetails, till, online } = useWorkspace();
  const { isOrganisationSaved, setIsOrganisationSaved } = useWorkspace();
  const [isJustSaved] = useState(isOrganisationSaved);
  useEffect(() => setIsOrganisationSaved(false), [setIsOrganisationSaved]);
  return (
    <Permitted page="organisation">
      <Organisation
        port={organisationDetails}
        organisationId={organisation.id}
        online={online}
        isJustSaved={isJustSaved}
        till={<TillSection port={till} />}
      />
    </Permitted>
  );
}
