"use client";

import type { ReactNode } from "react";

import { ParcelDetailView } from "./ParcelDetailView";
import { type ParcelDetailOptions, useParcelDetail } from "./useParcelDetail";

/** `extra` comes from another feature, and stands before what this page knows itself. */
export function ParcelDetail({ extra, ...options }: ParcelDetailOptions & { extra?: ReactNode }) {
  return <ParcelDetailView {...useParcelDetail(options)} extra={extra} />;
}
