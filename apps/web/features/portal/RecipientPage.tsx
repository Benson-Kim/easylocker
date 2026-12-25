"use client";

import { useRouter } from "next/navigation";

import { pages } from "../../lib/navigation/entries";
import { recipientHref } from "../recipients/model";
import { RecipientForm } from "../recipients/RecipientForm";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

/** `recipientId` is null for someone new. */
export function RecipientPage({ recipientId }: { recipientId: string | null }) {
  const router = useRouter();
  const { recipients, online, setRecipientDone } = useWorkspace();
  const toList = () => router.push(pages.recipients.path);
  return (
    <Permitted page="recipients">
      <RecipientForm
        key={recipientId ?? "new"}
        port={recipients}
        recipientId={recipientId}
        online={online}
        onDone={(done) => {
          setRecipientDone(done);
          toList();
        }}
        onCancel={toList}
        onOpen={(id) => router.push(recipientHref(id))}
      />
    </Permitted>
  );
}
