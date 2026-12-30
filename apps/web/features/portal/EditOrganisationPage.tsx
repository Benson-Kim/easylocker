"use client";

import { useRouter } from "next/navigation";

import { EDIT_ORGANISATION_PATH, pages } from "../../lib/navigation/entries";
import { signInHref } from "../../lib/navigation/returnPath";
import { OrganisationForm } from "../organisation/OrganisationForm";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function EditOrganisationPage() {
  const router = useRouter();
  const { organisation, organisationDetails, online, setIsOrganisationSaved } = useWorkspace();
  return (
    <Permitted page="organisation">
      <OrganisationForm
        port={organisationDetails}
        organisationId={organisation.id}
        online={online}
        signInHref={signInHref(EDIT_ORGANISATION_PATH)}
        onDone={(isSaved) => {
          setIsOrganisationSaved(isSaved);
          router.push(pages.organisation.path);
        }}
      />
    </Permitted>
  );
}
