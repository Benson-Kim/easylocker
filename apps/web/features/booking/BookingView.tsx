"use client";

import { Button } from "antd";
import { type ReactNode, useEffect, useRef } from "react";

import { PageHeader } from "../../components/PageHeader";
import { Section } from "../../components/Section";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { useIsWide } from "../../theme/useIsWide";
import styles from "./Booking.module.css";
import { BookingNotices } from "./BookingNotices";
import { BookingResultView } from "./BookingResultView";
import { DestinationFields } from "./DestinationFields";
import { DiscardButton } from "./DiscardButton";
import { dropOffOf, SECTIONS } from "./model";
import { ParcelFields } from "./ParcelFields";
import type { BookingPort } from "./port";
import { type RecipientAccess, RecipientFields } from "./RecipientFields";
import { ReviewFields } from "./ReviewFields";
import { ServiceFields } from "./ServiceFields";
import type { BookingWorkflow, Step } from "./useBooking";

const STEPS: readonly Step[] = [...SECTIONS, "review"];

export interface BookingViewProps {
  workflow: BookingWorkflow;
  port: BookingPort;
  access: RecipientAccess & { canSetCollection: boolean };
  onAnother: () => void;
  onDiscarded: () => void;
}

/** Moves to the first field that is wrong, or to the title of a step that has just opened. */
function useStepFocus({ step, corrections }: BookingWorkflow) {
  const page = useRef<HTMLDivElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const isFirst = useRef(true);
  useEffect(() => {
    if (isFirst.current) {
      isFirst.current = false;
      return;
    }
    const wrong = page.current?.querySelector<HTMLElement>('[aria-invalid="true"]');
    (wrong ?? heading.current)?.focus();
  }, [step, corrections]);
  return { page, heading };
}

function Actions({ workflow, isWide }: { workflow: BookingWorkflow; isWide: boolean }) {
  const { step, online, option, isSending, isChecking, next, back, review, confirm } = workflow;
  const { t } = useLanguage();
  if (step === "review") {
    return (
      <div className={styles.actions}>
        <Button
          type="primary"
          loading={isSending}
          disabled={online && (!option || isChecking)}
          onClick={() => void confirm()}
        >
          {t(online ? "book.confirm" : "book.saveOffline")}
        </Button>
        <Button disabled={isSending} onClick={back}>
          {t("book.back")}
        </Button>
      </div>
    );
  }
  return (
    <div className={styles.actions}>
      <Button type="primary" onClick={isWide ? review : next}>
        {t(isWide || step === "service" ? "book.review" : "book.next")}
      </Button>
      {isWide || step === "recipient" ? null : <Button onClick={back}>{t("book.back")}</Button>}
    </div>
  );
}

export function BookingView(props: BookingViewProps) {
  const { workflow, port, access, onAnother, onDiscarded } = props;
  const { step, result, isStored } = workflow;
  const { t } = useLanguage();
  const isWide = useIsWide();
  const { page, heading } = useStepFocus(workflow);
  const discard = () => {
    workflow.discard();
    onDiscarded();
  };
  if (result) {
    return (
      <BookingResultView
        result={result}
        dropOff={dropOffOf(workflow.form)?.name ?? null}
        onAnother={onAnother}
        onDiscard={discard}
      />
    );
  }

  const content: Record<Step, ReactNode> = {
    recipient: <RecipientFields workflow={workflow} port={port} access={access} />,
    parcel: <ParcelFields workflow={workflow} />,
    destination: (
      <DestinationFields
        workflow={workflow}
        port={port}
        canSetCollection={access.canSetCollection}
      />
    ),
    service: <ServiceFields workflow={workflow} />,
    review: <ReviewFields workflow={workflow} />,
  };
  const shown = isWide && step !== "review" ? SECTIONS : [step];
  const position = isWide
    ? null
    : t("book.step", { step: STEPS.indexOf(step) + 1, total: STEPS.length });
  return (
    <div ref={page} className={styles.page}>
      <PageHeader title={t("book.title")} detail={position ? <p>{position}</p> : null} />
      <BookingNotices workflow={workflow} />
      {shown.map((one) => (
        <Section
          key={one}
          title={t(`book.section.${one}`)}
          {...(one === step ? { headingRef: heading } : {})}
        >
          {content[one]}
        </Section>
      ))}
      <Actions workflow={workflow} isWide={isWide} />
      {isStored ? (
        <div>
          <DiscardButton onDiscard={discard} />
        </div>
      ) : null}
    </div>
  );
}
