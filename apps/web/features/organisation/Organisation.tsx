"use client";

import type { ReactNode } from "react";

import { OrganisationView } from "./OrganisationView";
import { type OrganisationOptions, useOrganisation } from "./useOrganisation";

/** `till` is the seller's till, which has a feature of its own. */
export function Organisation({ till, ...options }: OrganisationOptions & { till: ReactNode }) {
  return <OrganisationView {...useOrganisation(options)} till={till} />;
}
