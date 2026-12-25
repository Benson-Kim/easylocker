"use client";

import { RegistrationStatus } from "../registration/RegistrationStatus";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function RegistrationPage() {
  const { registration, organisation, online } = useWorkspace();
  return (
    <Permitted page="home">
      <RegistrationStatus port={registration} organisationId={organisation.id} online={online} />
    </Permitted>
  );
}
