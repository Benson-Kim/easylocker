"use client";

import { useRouter } from "next/navigation";
import { useCallback, useState } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { FailureState } from "../../components/FailureState";
import { newIdempotencyKey } from "../../lib/api/intent";
import { useClock } from "../../lib/clock/ClockProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { useLoad } from "../../lib/useLoad";
import { Booking, BookingNotAllowed } from "../booking/Booking";
import { type Draft, newDraft } from "../booking/drafts";
import type { BookingForm } from "../booking/model";
import { formLike } from "./model";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

interface BookingPageProps {
  draftId: string | null;
  /** Filled in from an older parcel. */
  copied?: BookingForm | null;
}

function BookingPage({ draftId, copied = null }: BookingPageProps) {
  const clock = useClock();
  const router = useRouter();
  const workspace = useWorkspace();
  const { organisation, outbox, booking, online, work, collectionArea } = workspace;
  const [initial] = useState<Draft | null>(() => {
    if (copied) return newDraft(newIdempotencyKey, clock(), copied);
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

/** Reads the older parcel first. Nothing of it is booked again until the person confirms. */
function CopiedBookingPage({ parcelId }: { parcelId: string }) {
  const { t } = useLanguage();
  const { parcelDetail } = useWorkspace();
  const load = useCallback(
    (signal: AbortSignal) => parcelDetail.load(parcelId, signal),
    [parcelDetail, parcelId],
  );
  const { state, reload } = useLoad(load);
  const [copied, setCopied] = useState<BookingForm | null>(null);
  if (state.kind === "ready" && !copied) setCopied(formLike(state.value));
  if (copied) return <BookingPage draftId={null} copied={copied} />;
  if (state.kind !== "failed") return <p role="status">{t("book.like.loading")}</p>;
  return (
    <>
      <FailureState
        failure={state.failure}
        title={t("book.like.title")}
        body={t("book.like.body")}
        onRetry={reload}
      />
      <ButtonLink href={pages.book.path}>{t("book.like.empty")}</ButtonLink>
    </>
  );
}

export interface BookPageProps {
  draftId: string | null;
  likeParcelId?: string | null;
}

export function BookPage({ draftId, likeParcelId = null }: BookPageProps) {
  const { status } = useWorkspace().organisation;
  return (
    <Permitted page="book">
      {status !== "active" ? (
        <BookingNotAllowed status={status} />
      ) : likeParcelId ? (
        <CopiedBookingPage key={likeParcelId} parcelId={likeParcelId} />
      ) : (
        <BookingPage key={draftId ?? "new"} draftId={draftId} />
      )}
    </Permitted>
  );
}
