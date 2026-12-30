import type { CommonRoute } from "../navigation/stack";
import type { Filter } from "../screens/shop/counter";
import type { HelpKind } from "../screens/me";

export type ShopRoute =
  | CommonRoute
  | { readonly name: "today" | "riders" | "more" }
  | { readonly name: "parcels"; readonly filter?: Filter }
  | { readonly name: "scan" | "find" | "duty" | "holds" | "hours" | "endDay" | "fromSeller" }
  /** `scannedAt` is the phone's elapsed time when this parcel was last in front of the camera. */
  | { readonly name: "parcel"; readonly parcelId: string; readonly scannedAt?: number }
  | { readonly name: "unknown"; readonly number: string }
  | { readonly name: "shelf"; readonly parcelIds: readonly string[] }
  | { readonly name: "lost"; readonly parcelId: string }
  /** `ticket` is a square that was scanned before the page opened. */
  | { readonly name: "receive"; readonly ticket?: string }
  | { readonly name: "toRider"; readonly parcelIds?: readonly string[] }
  | { readonly name: "handOut"; readonly parcelId: string; readonly scannedAt?: number }
  | { readonly name: "sellerBack"; readonly parcelId: string; readonly scannedAt?: number }
  | { readonly name: "help"; readonly kind: HelpKind | null }
  | { readonly name: "paper" | "copyList" };

/** Each of these makes a record, so somebody has to be on duty. */
const RECORDS: ReadonlySet<ShopRoute["name"]> = new Set([
  "receive",
  "toRider",
  "handOut",
  "sellerBack",
  "fromSeller",
  "endDay",
  "shelf",
  "lost",
]);

export const makesRecords = ({ name }: ShopRoute) => RECORDS.has(name);
