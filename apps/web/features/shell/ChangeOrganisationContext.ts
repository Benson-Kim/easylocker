"use client";

import { createContext, useContext } from "react";

/** Opens the organisation list from inside a page. Null when there is only one organisation. */
export const ChangeOrganisationContext = createContext<(() => void) | null>(null);

export function useChangeOrganisation(): (() => void) | null {
  return useContext(ChangeOrganisationContext);
}
