"use client";

import {
  CheckCircleFilled,
  DisconnectOutlined,
  EyeOutlined,
  FlagOutlined,
  HourglassOutlined,
  MessageOutlined,
  PauseCircleOutlined,
  PlusOutlined,
  PrinterOutlined,
  QuestionCircleOutlined,
  RollbackOutlined,
  SearchOutlined,
  StopOutlined,
  SwapOutlined,
} from "@ant-design/icons";
import { Button, Skeleton } from "antd";
import { useRef } from "react";

import { AsOf } from "../../components/AsOf";
import { ButtonLink } from "../../components/ButtonLink";
import { DetailList } from "../../components/DetailList";
import { FailureState } from "../../components/FailureState";
import { HiddenPhone } from "../../components/HiddenPhone";
import { moveTo } from "../../components/moveTo";
import { Notice } from "../../components/Notice";
import { BackLink, PageHeader } from "../../components/PageHeader";
import { Section } from "../../components/Section";
import { StateMessage } from "../../components/StateMessage";
import { StatusTag } from "../../components/StatusTag";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import { useChangeOrganisation } from "../shell/ChangeOrganisationContext";
import type { ParcelScreen } from "./model";
import { ParcelActionDialog } from "./ParcelActionDialog";
import styles from "./ParcelDetail.module.css";
import { ProblemNotice } from "./ProblemNotice";
import { Timeline } from "./Timeline";
import type { ParcelAction, ParcelDetailWorkflow } from "./useParcelDetail";

function NotFound() {
  const { t } = useLanguage();
  const changeOrganisation = useChangeOrganisation();
  return (
    <StateMessage
      Icon={SearchOutlined}
      title={t("parcel.notFound.title")}
      actions={
        <>
          <ButtonLink type="primary" href={pages.parcels.path}>
            {t("parcel.goToList")}
          </ButtonLink>
          {changeOrganisation ? (
            <Button icon={<SwapOutlined aria-hidden />} onClick={changeOrganisation}>
              {t("organisation.change")}
            </Button>
          ) : null}
        </>
      }
    >
      <p>{t("parcel.notFound.body")}</p>
    </StateMessage>
  );
}

interface ActionsSectionProps {
  screen: ParcelScreen;
  links: ParcelDetailWorkflow["links"];
  onStart: (action: ParcelAction) => void;
}

function ActionsSection({ screen, links, onStart }: ActionsSectionProps) {
  const { t } = useLanguage();
  const { canCancel, canRequestReturn, canPrintLabel } = screen;
  const label = canPrintLabel ? links.label : undefined;
  if (!canCancel && !canRequestReturn && !label && !links.problem && !links.another) return null;
  return (
    <Section title={t("parcel.actions")}>
      <div className={styles.actions}>
        {canRequestReturn ? (
          <Button icon={<RollbackOutlined aria-hidden />} onClick={() => onStart("return")}>
            {t("return.open")}
          </Button>
        ) : null}
        {label ? (
          <ButtonLink icon={<PrinterOutlined aria-hidden />} href={label}>
            {t("parcel.actions.label")}
          </ButtonLink>
        ) : null}
        {links.problem ? (
          <ButtonLink icon={<FlagOutlined aria-hidden />} href={links.problem}>
            {t("parcel.actions.problem")}
          </ButtonLink>
        ) : null}
        {links.another ? (
          <ButtonLink icon={<PlusOutlined aria-hidden />} href={links.another}>
            {t("parcel.actions.another")}
          </ButtonLink>
        ) : null}
        {canCancel ? (
          <Button danger icon={<StopOutlined aria-hidden />} onClick={() => onStart("cancel")}>
            {t("cancel.open")}
          </Button>
        ) : null}
      </div>
    </Section>
  );
}

function RecipientSection({ screen }: { screen: ParcelScreen }) {
  const { t } = useLanguage();
  const hours = screen.hours.length > 0 && {
    label: t("parcel.hours"),
    value: (
      <ul className={styles.hours}>
        {screen.hours.map(({ days, hours: open }) => (
          <li key={days}>{t("hours.line", { days, hours: open })}</li>
        ))}
      </ul>
    ),
  };
  return (
    <Section title={t("parcel.recipient")}>
      <DetailList
        items={[
          { label: t("parcel.recipient.name"), value: screen.recipientName },
          {
            label: t("parcel.recipient.phone"),
            value: <HiddenPhone phone={screen.recipientPhone} />,
          },
          ...screen.recipient,
          ...(hours ? [hours] : []),
        ]}
      />
      {screen.placeStatus ? (
        <p>
          <StatusTag domain="location" code={screen.placeStatus} />
        </p>
      ) : null}
    </Section>
  );
}

interface PaymentSectionProps {
  screen: ParcelScreen;
  /** Where it is answered. Undefined for whoever may not answer. */
  href: string | undefined;
}

function PaymentSection({ screen, href }: PaymentSectionProps) {
  const { payOnDelivery: amount, payOnDeliveryStatus: status, canAnswerPayment } = screen;
  const { t } = useLanguage();
  return (
    <Section title={t("parcel.payment")}>
      {amount ? (
        <>
          <p className={styles.strong}>{t("parcels.recipientPays", { amount })}</p>
          {status ? (
            <p>
              <StatusTag domain="payOnDelivery" code={status} />
            </p>
          ) : null}
          <p className={styles.quiet}>{t("parcel.payOnDelivery.direct")}</p>
          {canAnswerPayment && href ? (
            <div>
              <ButtonLink href={href}>{t("parcel.payOnDelivery.open")}</ButtonLink>
            </div>
          ) : null}
        </>
      ) : (
        <p>{t("parcel.payOnDelivery.none")}</p>
      )}
    </Section>
  );
}

function PaymentFacts({ screen, href }: PaymentSectionProps) {
  const { claim, pausedSince } = screen;
  const { t } = useLanguage();
  return (
    <>
      {claim ? (
        <Notice
          tone="attention"
          Icon={MessageOutlined}
          title={t("parcel.claim.title", claim)}
          body={t("parcel.claim.body")}
          action={
            href ? (
              <ButtonLink type="primary" href={href}>
                {t("parcel.claim.open")}
              </ButtonLink>
            ) : undefined
          }
        />
      ) : null}
      {pausedSince ? (
        <Notice
          tone="attention"
          Icon={PauseCircleOutlined}
          title={t("parcel.paused.title")}
          body={t("parcel.paused.body", { when: pausedSince })}
        />
      ) : null}
    </>
  );
}

function Facts({ screen }: { screen: ParcelScreen }) {
  const { t } = useLanguage();
  const { failedAttempts, cancelled, needsContentsCheck, hasUnconfirmed, pausedSince } = screen;
  const deadline = pausedSince ? null : screen.deadline;
  return (
    <>
      {hasUnconfirmed ? (
        <Notice
          tone="unknown"
          Icon={QuestionCircleOutlined}
          title={t("parcel.unconfirmed.title")}
          body={t("parcel.unconfirmed.body")}
        />
      ) : null}
      {needsContentsCheck ? (
        <Notice
          tone="attention"
          Icon={EyeOutlined}
          title={t("parcel.contentsCheck.title")}
          body={t("parcel.contentsCheck.body")}
        />
      ) : null}
      {deadline ? (
        <Notice
          tone="neutral"
          Icon={HourglassOutlined}
          title={t("parcel.deadline", { when: deadline })}
          body={t("parcel.deadline.body")}
        />
      ) : null}
      {failedAttempts ? <p>{failedAttempts}</p> : null}
      {cancelled ? (
        <p>
          {[t("parcel.cancelledBecause", { reason: cancelled.reason }), cancelled.note]
            .filter(Boolean)
            .join(" ")}
        </p>
      ) : null}
    </>
  );
}

/** Why it comes back, so that a seller who never asked for that can say so. */
function AskedBackNotice({
  screen,
  onDeny,
}: {
  screen: ParcelScreen;
  onDeny: (() => void) | null;
}) {
  const { t } = useLanguage();
  const { askedBack } = screen;
  if (!askedBack) return null;
  const isOurWord = askedBack.staffReason === "SELLER_ASKED";
  return (
    <Notice
      tone={isOurWord ? "attention" : "neutral"}
      Icon={RollbackOutlined}
      title={t(`askedBack.${askedBack.staffReason ?? askedBack.by}`)}
      body={t(isOurWord ? "askedBack.SELLER_ASKED.body" : "askedBack.follow")}
      action={isOurWord && onDeny ? <Button onClick={onDeny}>{t("deny.open")}</Button> : undefined}
    />
  );
}

/** The server does not say whether the place is still kept, so this is offered at any time. */
function PlaceSection({ place, name }: { place: ParcelDetailWorkflow["place"]; name: string }) {
  const { t } = useLanguage();
  const { keptUntil, problem, isBusy, keep } = place;
  return (
    <Section title={t("parcel.place.title", { place: name })}>
      <p>{t("parcel.place.body")}</p>
      {keptUntil ? (
        <Notice
          tone="done"
          Icon={CheckCircleFilled}
          title={t("parcel.place.done.title", { when: keptUntil })}
          body={t("parcel.place.done.body")}
        />
      ) : null}
      {problem ? <ProblemNotice problem={problem} /> : null}
      <div>
        <Button loading={isBusy} onClick={keep}>
          {t(problem?.kind === "unknown" ? "parcel.action.checkAgain" : "parcel.place.keep")}
        </Button>
      </div>
    </Section>
  );
}

export function ParcelDetailView(workflow: ParcelDetailWorkflow) {
  const { state, screen, reload, online, staleAfter, done, place, dialog, links } = workflow;
  const { canDeny } = workflow;
  const { t } = useLanguage();
  const opener = useRef<HTMLElement | null>(null);
  const page = useRef<HTMLDivElement>(null);
  const finished = useRef<HTMLDivElement>(null);

  const back = { href: pages.parcels.path, label: t("parcel.back") };

  if (state.kind === "failed") {
    if (state.failure.kind === "notFound") return <NotFound />;
    return (
      <>
        <BackLink {...back} />
        <FailureState
          failure={state.failure}
          title={t("parcel.error.title")}
          body={t("parcel.error.body")}
          onRetry={reload}
        />
      </>
    );
  }
  if (state.kind === "loading" || !screen) {
    return (
      <>
        <PageHeader
          back={back}
          title={t("parcel.title")}
          detail={<p role="status">{t("parcel.loading")}</p>}
        />
        <div aria-hidden>
          <Skeleton active={false} paragraph={{ rows: 6 }} />
        </div>
      </>
    );
  }

  const start = (action: ParcelAction) => {
    opener.current = document.activeElement as HTMLElement | null;
    dialog.start(action);
  };
  const returnFocus = () => {
    if (finished.current) return moveTo(finished.current);
    const target = opener.current?.isConnected ? opener.current : page.current;
    target?.focus();
  };

  return (
    <div ref={page} tabIndex={-1} className={styles.page}>
      <PageHeader
        back={back}
        title={screen.code}
        tag={<StatusTag domain="parcel" code={screen.status} />}
        detail={
          <AsOf at={state.value.asOf} staleAfter={staleAfter} onRefresh={reload} subject="page" />
        }
      />
      {state.isRefreshFailed || !online ? (
        <Notice
          tone="attention"
          Icon={DisconnectOutlined}
          title={t("parcel.refreshFailed.title")}
          body={t("parcels.refreshFailed.body")}
          action={<Button onClick={reload}>{t("action.tryAgain")}</Button>}
        />
      ) : null}
      {done ? (
        <div ref={finished} tabIndex={-1} className={styles.finished}>
          <Notice
            tone="done"
            Icon={CheckCircleFilled}
            title={t(`${done}.done.title`)}
            body={t(`${done}.done.body`)}
          />
        </div>
      ) : null}
      <PaymentFacts screen={screen} href={links.payment} />
      <AskedBackNotice
        screen={screen}
        onDeny={canDeny && done !== "deny" ? () => start("deny") : null}
      />
      {screen.isBackByOurWord && links.withMe ? (
        <Notice
          tone="attention"
          Icon={RollbackOutlined}
          title={t("byOurWord.title")}
          body={t("byOurWord.body")}
          action={<ButtonLink href={links.withMe}>{t("byOurWord.open")}</ButtonLink>}
        />
      ) : null}
      <Facts screen={screen} />
      <div className={styles.columns}>
        <div className={styles.column}>
          <Section title={t("parcel.timeline")}>
            <Timeline entries={screen.timeline} hasEarlier={screen.hasEarlierHandoffs} />
          </Section>
          <Section title={t("parcel.parcel")}>
            <DetailList items={screen.contents} />
          </Section>
        </div>
        <div className={styles.column}>
          <RecipientSection screen={screen} />
          {screen.placeToKeep && place.isOffered ? (
            <PlaceSection place={place} name={screen.placeToKeep} />
          ) : null}
          <PaymentSection screen={screen} href={links.payment} />
          <Section title={t("parcel.price")}>
            <DetailList amounts items={screen.price} />
            <p className={styles.quiet}>{t("parcel.price.fixed")}</p>
          </Section>
          <ActionsSection screen={screen} links={links} onStart={start} />
        </div>
      </div>
      <ParcelActionDialog dialog={dialog} action="cancel" onClosed={returnFocus} />
      <ParcelActionDialog dialog={dialog} action="return" onClosed={returnFocus} />
      <ParcelActionDialog dialog={dialog} action="deny" onClosed={returnFocus} />
    </div>
  );
}
