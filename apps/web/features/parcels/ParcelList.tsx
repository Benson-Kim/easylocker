"use client";

import { ParcelListView } from "./ParcelListView";
import { type ParcelListOptions, useParcelList } from "./useParcelList";

export function ParcelList(options: ParcelListOptions) {
  return <ParcelListView {...useParcelList(options)} />;
}
