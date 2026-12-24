"use client";

import { useRouter } from "next/navigation";
import { useCallback, useState } from "react";

import { pages } from "../../lib/navigation/entries";
import { Booking, BookingNotAllowed } from "../booking/Booking";
import type { Draft } from "../booking/drafts";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

function BookingPage({ draftId }: { draftId: string | null }) {
  const router = useRouter();
  const workspace = useWorkspace();
  const { organisation, outbox, booking, online, work, collectionArea } = workspace;
  const [initial] = useState<Draft | null>(() => {
    if (draftId === null) return work.current;
    if (work.current?.id === draftId) return work.current;
    return outbox.drafts.find(({ id }) => id === draftId) ?? null;
  });
  const [round, setRound] = useState(0);
  const onWork = useCallback(
    (draft: Draft | null) => {
      work.current = draft;
    },
    [work],
  );
  const { permissions } = organisation;
  return (
    <Booking
      key={round}
      port={booking}
      outbox={outbox}
      online={online}
      initial={round === 0 ? initial : null}
      collectionArea={collectionArea}
      onWork={onWork}
      onSessionLost={workspace.reloadSession}
      access={{
        canPick: permissions.includes("recipients.read"),
        canSave: permissions.includes("recipients.manage"),
        canSetCollection: permissions.includes("organisations.update"),
      }}
      onAnother={() => {
        setRound((count) => count + 1);
        router.replace(pages.book.path);
      }}
      onDiscarded={() => router.replace(pages.parcels.path)}
    />
  );
}

export function BookPage({ draftId }: { draftId: string | null }) {
  const { status } = useWorkspace().organisation;
  return (
    <Permitted page="book">
      {status === "active" ? (
        <BookingPage key={draftId ?? "new"} draftId={draftId} />
      ) : (
        <BookingNotAllowed status={status} />
      )}
    </Permitted>
  );
}
