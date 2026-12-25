"use client";

import { useRouter } from "next/navigation";
import { useCallback, useMemo, useState } from "react";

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
import { formLike, formTo, labelHref } from "./model";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

interface BookingPageProps {
  draftId: string | null;
  /** Filled in from an older parcel. */
  copied?: BookingForm | null;
  /** Opens on the price and the last question, for a draft that is ready to go. */
  isReview?: boolean;
}

function BookingPage({ draftId, copied = null, isReview = false }: BookingPageProps) {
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
      startsAt={round === 0 && initial && isReview ? "review" : "recipient"}
      collectionArea={collectionArea}
      onWork={onWork}
      labelHref={labelHref}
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

interface CopiedBookingPageProps {
  /** Reads what the form starts from. Nothing is booked until the person confirms. */
  copy: (signal: AbortSignal) => Promise<BookingForm>;
}

function CopiedBookingPage({ copy }: CopiedBookingPageProps) {
  const { t } = useLanguage();
  const { state, reload } = useLoad(copy);
  const [copied, setCopied] = useState<BookingForm | null>(null);
  if (state.kind === "ready" && !copied) setCopied(state.value);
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
  /** Start from an older parcel. */
  likeParcelId?: string | null;
  /** Start with a saved recipient. */
  recipientId?: string | null;
  isReview?: boolean;
}

export function BookPage(props: BookPageProps) {
  const { draftId, likeParcelId = null, recipientId = null, isReview = false } = props;
  const { organisation, parcelDetail, recipients } = useWorkspace();
  const { status } = organisation;
  const copy = useMemo(() => {
    if (likeParcelId) {
      return async (signal: AbortSignal) => formLike(await parcelDetail.load(likeParcelId, signal));
    }
    if (recipientId) {
      return async (signal: AbortSignal) => formTo(await recipients.read(recipientId, signal));
    }
    return null;
  }, [likeParcelId, recipientId, parcelDetail, recipients]);
  return (
    <Permitted page="book">
      {status !== "active" ? (
        <BookingNotAllowed status={status} />
      ) : copy ? (
        <CopiedBookingPage key={likeParcelId ?? recipientId} copy={copy} />
      ) : (
        <BookingPage key={draftId ?? "new"} draftId={draftId} isReview={isReview} />
      )}
    </Permitted>
  );
}
