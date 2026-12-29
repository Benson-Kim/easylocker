"use client";

import { RecipientListView } from "./RecipientListView";
import { type RecipientListOptions, useRecipientList } from "./useRecipientList";

export function RecipientList(options: RecipientListOptions) {
  return <RecipientListView {...useRecipientList(options)} />;
}
