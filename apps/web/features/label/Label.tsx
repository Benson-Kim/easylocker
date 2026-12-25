"use client";

import { LabelView } from "./LabelView";
import { type LabelOptions, useLabel } from "./useLabel";

export function Label(options: LabelOptions) {
  return <LabelView {...useLabel(options)} />;
}
