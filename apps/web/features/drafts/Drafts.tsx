"use client";

import { DraftsView } from "./DraftsView";
import { type DraftsOptions, useDrafts } from "./useDrafts";

export function Drafts(options: DraftsOptions) {
  return <DraftsView {...useDrafts(options)} />;
}
