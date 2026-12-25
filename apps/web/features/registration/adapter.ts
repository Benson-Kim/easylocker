import type { ApiClient } from "../../lib/api/client";
import { DEFAULT_COUNTRY } from "../../lib/format/defaults";
import type { RegistrationPort } from "./port";

export function registrationAdapter(api: ApiClient): RegistrationPort {
  return {
    register: async ({ legalType, name, phone, email, address, taxNumber }, key) => {
      const { id } = await api.registerSeller(
        {
          legal_type: legalType,
          country: DEFAULT_COUNTRY,
          name,
          phone,
          email,
          address,
          tax_id: taxNumber ? { kind: "KRA_PIN", value: taxNumber } : null,
        },
        key,
      );
      return { organisationId: id };
    },
    read: async (organisationId, signal) => {
      const { as_of, name, phone, legal_type, status } = await api.organisation(
        organisationId,
        signal,
      );
      return {
        asOf: Date.parse(as_of),
        name,
        phone,
        legalType: legal_type,
        status,
        documents: null,
        reason: null,
      };
    },
  };
}
