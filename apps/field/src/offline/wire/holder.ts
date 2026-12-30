import type { HolderKind } from "@easylocker/rules";

import { hasExactly, isOneOf, isText } from "./shape";

export type HolderRef = { readonly kind: HolderKind; readonly id: string };

export const isHolder = hasExactly({
  kind: isOneOf("SELLER", "RIDER", "LOCATION", "COMPARTMENT", "RECIPIENT", "OPERATOR"),
  id: isText,
});
