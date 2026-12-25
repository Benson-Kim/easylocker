"use client";

import { ReturnsView } from "./ReturnsView";
import { type ReturnsOptions, useReturns } from "./useReturns";

export function Returns(options: ReturnsOptions) {
  return <ReturnsView {...useReturns(options)} />;
}
