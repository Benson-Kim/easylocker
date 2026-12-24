"use client";

import { ParcelDetailView } from "./ParcelDetailView";
import { type ParcelDetailOptions, useParcelDetail } from "./useParcelDetail";

export function ParcelDetail(props: ParcelDetailOptions) {
  return <ParcelDetailView {...useParcelDetail(props)} />;
}
