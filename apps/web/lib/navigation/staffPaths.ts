const under = (path: string) => (id: string) => `${path}/${encodeURIComponent(id)}`;

/** Addresses that more than one of the staff pages lead to. */
export const deviceHref = under("/devices");
export const placeHref = under("/places");
export const parcelHref = under("/parcels");
export const correctHref = (id: string) => `${parcelHref(id)}/correct`;
export const riderHref = (id: string) => `${parcelHref(id)}/rider`;
/** Another number for the recipient, for the seller and for our staff. */
export const numberHref = (id: string) => `${parcelHref(id)}/number`;
export const approvalHref = under("/approvals");
export const openingHref = under("/approvals/opening");
/** Where a role is given: one more, or in place of the one that is named. */
export const personRoleHref = (personId: string, insteadId: string | null) =>
  `${personHref(personId)}/role${insteadId ? `?instead=${encodeURIComponent(insteadId)}` : ""}`;
/** What colleagues have to know about each other. The home page leads there. */
export const NOTICES_PATH = "/notices";
export const staffRequestHref = under("/approvals/person");
export const settingRequestHref = under("/approvals/setting");
export const sellerHref = under("/sellers");
export const personHref = under("/users");
export const settingHref = under("/settings");

const RECORD_ID = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;

/** An id out of the address bar, or null for anything that cannot be one. */
export function recordId(value: unknown): string | null {
  return typeof value === "string" && RECORD_ID.test(value) ? value : null;
}
