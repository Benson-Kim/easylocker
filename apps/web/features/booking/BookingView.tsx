"use client";

import { Button } from "antd";
import { type KeyboardEvent, type ReactNode, type RefObject, useEffect, useRef } from "react";

import { ActionBar } from "../../components/ActionBar";
import { BackLink } from "../../components/PageHeader";
import { Section } from "../../components/Section";
import { StepBack, StepHeader } from "../../components/StepHeader";
import { formatMoney } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { useIsWide } from "../../theme/useIsWide";
import styles from "./Booking.module.css";
import { BookingNotices } from "./BookingNotices";
import { BookingResultView } from "./BookingResultView";
import { DestinationFields } from "./DestinationFields";
import { DiscardButton } from "./DiscardButton";
import { dropOffOf, type Section as SectionId, SECTIONS, type Step } from "./model";
import { ParcelFields } from "./ParcelFields";
import { PaymentFields } from "./PaymentFields";
import type { BookingPort } from "./port";
import { PriceSection } from "./PriceSection";
import { type RecipientAccess, RecipientFields } from "./RecipientFields";
import { totalItem } from "./review";
import { ReviewFields } from "./ReviewFields";
import { ServiceFields } from "./ServiceFields";
import type { BookingWorkflow } from "./useBooking";

export interface BookingViewProps {
  workflow: BookingWorkflow;
  port: BookingPort;
  access: RecipientAccess & {
    canSetCollection: boolean;
    /** Where the till is set. Null for whoever may not do that. */
    tillHref: string | null;
  };
  /** Where a label can be printed. Left out while there is no such page. */
  labelHref?: ((parcelId: string) => string) | undefined;
  /** The form takes the place of something else on the same page, so its title is said. */
  takesFocus?: boolean;
  onAnother: () => void;
  onDiscarded: () => void;
}

/** Moves to the first field that is wrong, or to the title of a step that has just opened. */
function useStepFocus({ step, corrections }: BookingWorkflow, takesFocus: boolean) {
  const page = useRef<HTMLDivElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const isFirst = useRef(!takesFocus);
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

function ReviewActions({ workflow }: { workflow: BookingWorkflow }) {
  const { online, option, priceChange, isSending, isChecking, back, confirm } = workflow;
  const { t } = useLanguage();
  const confirmLabel =
    priceChange && online
      ? t("book.confirmAt", { total: formatMoney(priceChange.after) })
      : t(online ? "book.confirm" : "book.saveOffline");
  return (
    <>
      <Button
        type="primary"
        loading={isSending}
        disabled={online && (!option || isChecking)}
        onClick={() => void confirm()}
      >
        {confirmLabel}
      </Button>
      {priceChange ? (
        <Button disabled={isSending} onClick={back}>
          {t("book.doNotBook")}
        </Button>
      ) : null}
    </>
  );
}

function Actions({ workflow, isWide }: { workflow: BookingWorkflow; isWide: boolean }) {
  const { step, steps, next, review, isFixing } = workflow;
  const { t } = useLanguage();
  if (step === "review") return <ReviewActions workflow={workflow} />;
  const following = (steps[steps.indexOf(step) + 1] ?? "review") as Exclude<Step, "recipient">;
  return (
    <Button type="primary" onClick={isWide ? review : next}>
      {t(isFixing ? "book.backToCheck" : isWide ? "book.review" : `book.nextTo.${following}`)}
    </Button>
  );
}

function Total({ workflow }: { workflow: BookingWorkflow }) {
  const { t } = useLanguage();
  const total = totalItem(workflow, { t });
  return total ? (
    <p className={styles.total}>
      <span>{total.label}</span>
      <span>{total.value}</span>
    </p>
  ) : null;
}

/** Enter in a text field goes on, as it does in any form. Parts with a form of their own keep it. */
function isEnterToGoOn(event: KeyboardEvent<HTMLElement>): boolean {
  const { target, currentTarget, key, nativeEvent } = event;
  return (
    key === "Enter" &&
    !nativeEvent.isComposing &&
    target instanceof HTMLInputElement &&
    !["checkbox", "radio"].includes(target.type) &&
    currentTarget.contains(target) &&
    target.closest("form") === null
  );
}

function Header({ workflow, isWide, heading }: HeaderProps) {
  const { step, steps, previous, isSending, back } = workflow;
  const { t } = useLanguage();
  const list = <BackLink href={pages.parcels.path} label={t("parcel.back")} />;
  if (isWide) {
    const isReview = step === "review";
    return (
      <div className={styles.header}>
        {isReview ? <StepBack label={t("book.backToForm")} onClick={back} /> : list}
        <h1 {...(isReview ? { ref: heading } : {})} tabIndex={-1} className={styles.title}>
          {t(isReview ? "book.section.review" : "book.title")}
        </h1>
      </div>
    );
  }
  return (
    <StepHeader
      current={steps.indexOf(step) + 1}
      total={steps.length}
      title={t(`book.section.${step}`)}
      headingRef={heading}
      back={
        previous && !isSending ? (
          <StepBack label={t(`book.section.${previous}`)} onClick={back} />
        ) : previous ? null : (
          list
        )
      }
    />
  );
}

interface HeaderProps {
  workflow: BookingWorkflow;
  isWide: boolean;
  heading: RefObject<HTMLHeadingElement | null>;
}

export function BookingView(props: BookingViewProps) {
  const { workflow, port, access, labelHref, takesFocus = false } = props;
  const { onAnother, onDiscarded } = props;
  const { step, result, isStored } = workflow;
  const { t } = useLanguage();
  const isWide = useIsWide();
  const { page, heading } = useStepFocus(workflow, takesFocus);
  const discard = () => {
    workflow.discard();
    onDiscarded();
  };
  if (result) {
    return (
      <BookingResultView
        result={result}
        form={workflow.form}
        dropOff={dropOffOf(workflow.form)?.name ?? null}
        labelHref={labelHref}
        isAsking={workflow.isAsking}
        onAskAgain={workflow.askAgain}
        onAnother={() => {
          workflow.leave();
          onAnother();
        }}
        onDiscard={discard}
      />
    );
  }

  const content: Record<SectionId, ReactNode> = {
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
    payment: <PaymentFields workflow={workflow} tillHref={access.tillHref} />,
  };
  const discardButton =
    isStored || workflow.keeping ? (
      <div>
        <DiscardButton of={isStored ? "discard" : "unfinished.discard"} onDiscard={discard} />
      </div>
    ) : null;
  const form =
    step === "review" ? (
      <ReviewFields workflow={workflow} />
    ) : isWide ? (
      SECTIONS.map((one, index) => (
        <Section
          key={one}
          title={t("book.numbered", { number: index + 1, title: t(`book.section.${one}`) })}
          {...(one === step ? { headingRef: heading } : {})}
        >
          {content[one]}
        </Section>
      ))
    ) : (
      content[step]
    );

  return (
    <div
      ref={page}
      className={styles.page}
      onKeyDown={(event) => {
        if (!isEnterToGoOn(event)) return;
        event.preventDefault();
        if (isWide) workflow.review();
        else workflow.next();
      }}
    >
      <Header workflow={workflow} isWide={isWide} heading={heading} />
      <BookingNotices workflow={workflow} />
      <div className={styles.layout}>
        <div className={styles.main}>
          {form}
          {isWide ? discardButton : null}
        </div>
        <div className={isWide ? styles.aside : styles.phoneEnd}>
          {isWide || step === "review" ? <PriceSection workflow={workflow} /> : null}
          {isWide ? null : discardButton}
          {step === "review" && workflow.online ? (
            <p className={styles.quiet}>{t("book.canCancel")}</p>
          ) : null}
          {isWide ? (
            <div className={styles.actions}>
              <Actions workflow={workflow} isWide />
            </div>
          ) : null}
        </div>
      </div>
      {isWide ? null : (
        <ActionBar>
          <Total workflow={workflow} />
          <Actions workflow={workflow} isWide={false} />
        </ActionBar>
      )}
    </div>
  );
}
