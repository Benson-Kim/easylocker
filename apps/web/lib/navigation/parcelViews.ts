import { pages } from "./entries";

/** Groups of parcels that other pages link to. */
export const PARCEL_VIEWS = ["attention", "transit", "waiting", "delivered"] as const;
export type ParcelView = (typeof PARCEL_VIEWS)[number];

export const parcelViewHref = (view: ParcelView) =>
  `${pages.parcels.path}?${new URLSearchParams({ show: view })}`;

/** The value comes from the address bar, so anything unexpected shows every parcel. */
export function parcelViewFrom(value: unknown): ParcelView | null {
  return PARCEL_VIEWS.find((view) => view === value) ?? null;
}
