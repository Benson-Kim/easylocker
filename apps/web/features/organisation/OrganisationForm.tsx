"use client";

import { OrganisationFormView } from "./OrganisationFormView";
import { type OrganisationFormOptions, useOrganisationForm } from "./useOrganisationForm";

export function OrganisationForm(options: OrganisationFormOptions) {
  return <OrganisationFormView {...useOrganisationForm(options)} />;
}
