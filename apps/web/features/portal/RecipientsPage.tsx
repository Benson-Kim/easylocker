"use client";

import { RecipientList } from "../recipients/RecipientList";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function RecipientsPage() {
  const { organisation, recipients, online, onSynced } = useWorkspace();
  const { permissions, status } = organisation;
  return (
    <Permitted page="recipients">
      <RecipientList
        port={recipients}
        online={online}
        canManage={permissions.includes("recipients.manage")}
        canBook={permissions.includes("parcels.book") && status === "active"}
        onLoaded={onSynced}
      />
    </Permitted>
  );
}
