const under = (path: string) => (id: string) => `${path}/${encodeURIComponent(id)}`;

/** Addresses that more than one of the staff pages lead to. */
export const deviceHref = under("/devices");
export const placeHref = under("/places");
export const parcelHref = under("/parcels");
export const approvalHref = under("/approvals");
export const openingHref = under("/approvals/opening");
export const sellerHref = under("/sellers");
export const settingHref = under("/settings");
