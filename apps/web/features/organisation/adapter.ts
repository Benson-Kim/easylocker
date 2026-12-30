import type { ApiClient } from "../../lib/api/client";
import type { OrganisationPort } from "./port";

export function organisationAdapter(api: ApiClient): OrganisationPort {
  return {
    read: async (organisationId, signal) => {
      const answer = await api.organisation(organisationId, signal);
      const { name, status, phone, email, address } = answer;
      return {
        asOf: Date.parse(answer.as_of),
        name,
        status,
        legalType: answer.legal_type,
        taxNumber: answer.tax_id_masked,
        phone,
        email,
        address,
      };
    },
  };
}
