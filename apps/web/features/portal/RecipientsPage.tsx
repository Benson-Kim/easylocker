"use client";

import { useEffect, useState } from "react";

import { RecipientList } from "../recipients/RecipientList";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

export function RecipientsPage() {
  const { organisation, recipients, online, onSynced, ...workspace } = useWorkspace();
  const { recipientDone, setRecipientDone } = workspace;
  const [done] = useState(recipientDone);
  useEffect(() => setRecipientDone(null), [setRecipientDone]);
  const { permissions, status } = organisation;
  return (
    <Permitted page="recipients">
      <RecipientList
        port={recipients}
        online={online}
        canManage={permissions.includes("recipients.manage")}
        canBook={permissions.includes("parcels.book") && status === "active"}
        onLoaded={onSynced}
        done={done}
      />
    </Permitted>
  );
}
