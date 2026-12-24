import type { OrganisationOption } from "../../components/OrgSwitcher";
import type { DeviceKind } from "../../components/syncNotices";

export interface SessionOrganisation extends OrganisationOption {
  /** The union across every role held here, as the server sends it. */
  permissions: readonly string[];
  timeZone: string;
}

export interface Session {
  personName: string;
  organisations: readonly SessionOrganisation[];
  currentOrganisationId: string;
  supportPhone: string | null;
}

export type ShellDialog = "more" | "organisations" | "signOut";

export function currentOrganisation(session: Session): SessionOrganisation {
  const found = session.organisations.find(({ id }) => id === session.currentOrganisationId);
  if (!found) throw new Error("The session names an organisation the person does not belong to");
  return found;
}

export function deviceKind(isWide: boolean): DeviceKind {
  return isWide ? "computer" : "phone";
}

/** Signing out asks first only when it would destroy something. */
export function signOutStep(unsent: number): "confirm" | "signOut" {
  return unsent > 0 ? "confirm" : "signOut";
}
