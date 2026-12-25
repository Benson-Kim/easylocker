"use client";

import { Drafts } from "../drafts/Drafts";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function DraftsPage() {
  const { outbox, online, organisation } = useWorkspace();
  return (
    <Permitted page="drafts">
      <Drafts port={outbox} online={online} canSend={organisation.status === "active"} />
    </Permitted>
  );
}
