"use client";

import type { ReactNode } from "react";

import { closedPages, type PageId } from "../../lib/navigation/entries";
import { canOpen, menuFor } from "../../lib/navigation/menu";
import { NoPermission } from "../shell/NoPermission";
import { useWorkspace } from "./WorkspaceContext";

/** Saves a wasted request. The server is what really decides. */
export function Permitted({ page, children }: { page: PageId; children: ReactNode }) {
  const { organisation } = useWorkspace();
  if (canOpen(page, organisation.permissions)) return children;
  const goTo = menuFor(organisation.permissions, closedPages).all.at(0) ?? null;
  return <NoPermission page={page} organisationName={organisation.name} goTo={goTo} />;
}
