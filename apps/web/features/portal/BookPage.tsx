"use client";

import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { FailureState } from "../../components/FailureState";
import { newIdempotencyKey } from "../../lib/api/intent";
import { useClock } from "../../lib/clock/ClockProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { switches } from "../../lib/switches";
import { useLoad } from "../../lib/useLoad";
import { Booking, BookingNotAllowed } from "../booking/Booking";
import { newDraft } from "../booking/drafts";
import type { BookingForm } from "../booking/model";
import { type Opened, type Opening, openingOf } from "../booking/opening";
import { UnfinishedQuestion } from "../booking/UnfinishedQuestion";
import { formLike, formTo, labelHref } from "./model";
import { Permitted } from "./Permitted";
import { useWorkspace } from "./WorkspaceContext";

const emptyBooking: Opened = { kind: "open", draft: null, step: "recipient" };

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
  const { organisation, outbox, booking, online, collectionArea } = workspace;
  const [opening, setOpening] = useState<Opening>(() => {
    const wanted = copied
      ? newDraft(newIdempotencyKey, clock(), copied)
      : (outbox.drafts.find(({ id }) => id === draftId) ?? null);
    return openingOf({
      unfinished: outbox.unfinished(),
      drafts: outbox.drafts,
      wanted,
      step: wanted && isReview ? "review" : "recipient",
    });
  });
  const [isAnswered, setIsAnswered] = useState(false);
  const [round, setRound] = useState(0);
  const { permissions } = organisation;
  if (opening.kind === "ask") {
    const { unfinished, otherwise } = opening;
    const answer = (chosen: Opened) => {
      setIsAnswered(true);
      setOpening(chosen);
    };
    return (
      <UnfinishedQuestion
        question={opening}
        onGoOn={() => answer({ kind: "open", ...unfinished })}
        onGiveUp={() => {
          outbox.dropUnfinished(unfinished.draft.id);
          answer(otherwise);
        }}
      />
    );
  }
  const { draft, step }: Opened = round === 0 ? opening : emptyBooking;
  return (
    <Booking
      key={round}
      port={booking}
      outbox={outbox}
      online={online}
      initial={draft}
      startsAt={step}
      offersPayOnDelivery={switches.payOnDelivery}
      takesFocus={round > 0 || isAnswered}
      collectionArea={collectionArea}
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
