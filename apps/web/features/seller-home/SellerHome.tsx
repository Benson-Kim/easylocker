"use client";

import { SellerHomeView } from "./SellerHomeView";
import { type SellerHomeOptions, useSellerHome } from "./useSellerHome";

export function SellerHome(options: SellerHomeOptions) {
  return <SellerHomeView {...useSellerHome(options)} />;
}
