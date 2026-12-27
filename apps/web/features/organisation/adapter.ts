import type { ApiClient } from "../../lib/api/client";
import type { OrganisationDetails, OrganisationPort } from "./port";

type OrganisationDto = Awaited<ReturnType<ApiClient["organisation"]>>;

function detailsOf(answer: OrganisationDto): OrganisationDetails {
  const { version, name, status, phone, email, address } = answer;
  return {
    asOf: Date.parse(answer.as_of),
    version,
    name,
    status,
    stoppedBecause: null,
    legalType: answer.legal_type,
    taxNumber: answer.tax_id_masked,
    phone,
    email,
    address,
    documents: null,
  };
}

export function organisationAdapter(api: ApiClient): OrganisationPort {
  return {
    read: async (organisationId, signal) =>
      detailsOf(await api.organisation(organisationId, signal)),
    change: async ({ organisationId, ...change }, key) =>
      detailsOf(await api.changeOrganisation(organisationId, change, key)),
    inClash: ({ clash }) => {
      if (!clash) return null;
      const values = clash.values as Partial<OrganisationDto>;
      if (typeof values.name !== "string" || typeof values.phone !== "string") return null;
      return detailsOf({ ...(values as OrganisationDto), version: clash.version });
    },
  };
}
