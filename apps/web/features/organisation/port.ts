export interface OrganisationDetails {
  asOf: number;
  name: string;
  /** Such as `pending`, `active` or `suspended`. */
  status: string;
  legalType: "individual" | "business";
  /** The last characters only, as the server sends it. */
  taxNumber: string | null;
  phone: string;
  email: string | null;
  address: string | null;
}

export interface OrganisationPort {
  /** Rejects with ApiFailure. */
  read: (organisationId: string, signal: AbortSignal) => Promise<OrganisationDetails>;
}
