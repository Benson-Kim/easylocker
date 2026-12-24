"use client";

import {
  CheckCircleFilled,
  ClockCircleOutlined,
  DisconnectOutlined,
  EyeOutlined,
} from "@ant-design/icons";
import { Button, Skeleton } from "antd";
import { useRef } from "react";

import { AsOf } from "../../components/AsOf";
import { ButtonLink } from "../../components/ButtonLink";
import { DetailList } from "../../components/DetailList";
import { FailureState } from "../../components/FailureState";
import { Notice } from "../../components/Notice";
import { PageHeader } from "../../components/PageHeader";
import { Section } from "../../components/Section";
import { StatusTag } from "../../components/StatusTag";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { pages } from "../../lib/navigation/entries";
import type { ParcelScreen } from "./model";
import { ParcelActionDialog } from "./ParcelActionDialog";
import styles from "./ParcelDetail.module.css";
import { ProblemNotice } from "./ProblemNotice";
import { Timeline } from "./Timeline";
import type { ParcelAction, ParcelDetailWorkflow } from "./useParcelDetail";

function BackToList() {
  const { t } = useLanguage();
  return <ButtonLink href={pages.parcels.path}>{t("parcel.back")}</ButtonLink>;
}

function RecipientSection({ screen }: { screen: ParcelScreen }) {
  const { t } = useLanguage();
  return (
    <Section title={t("parcel.recipient")}>
      <DetailList items={screen.recipient} />
      {screen.hours.length > 0 ? (
        <div>
          <p className={styles.quiet}>{t("parcel.hours")}</p>
          <ul className={styles.hours}>
            {screen.hours.map(({ days, hours }) => (
              <li key={days}>{t("hours.line", { days, hours })}</li>
            ))}
          </ul>
        </div>
      ) : null}
      {screen.placeStatus ? (
        <p>
          <StatusTag domain="location" code={screen.placeStatus} />
        </p>
      ) : null}
    </Section>
  );
}

function PayOnDeliverySection({ amount }: { amount: string | null }) {
  const { t } = useLanguage();
  return (
    <Section title={t("parcel.payOnDelivery")}>
      {amount ? (
        <>
          <p className={styles.strong}>{amount}</p>
          <p>{t("parcel.payOnDelivery.direct")}</p>
        </>
      ) : (
        <p>{t("parcel.payOnDelivery.none")}</p>
      )}
    </Section>
  );
}

function Facts({ screen }: { screen: ParcelScreen }) {
  const { t } = useLanguage();
  const { deadline, failedAttempts, cancelled, needsContentsCheck } = screen;
  return (
    <>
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
          tone="attention"
          Icon={ClockCircleOutlined}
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
  const { state, screen, reload, online, staleAfter, done, place, dialog } = workflow;
  const { t } = useLanguage();
  const opener = useRef<HTMLElement | null>(null);
  const page = useRef<HTMLDivElement>(null);

  if (state.kind === "failed") {
    const isMissing = state.failure.kind === "notFound";
    return (
      <>
        <FailureState
          failure={state.failure}
          title={t(isMissing ? "parcel.notFound.title" : "parcel.error.title")}
          body={t(isMissing ? "parcel.notFound.body" : "parcel.error.body")}
          onRetry={reload}
        />
        <div className={styles.back}>
          <BackToList />
        </div>
      </>
    );
  }
  if (state.kind === "loading" || !screen) {
    return (
      <>
        <PageHeader title={t("parcel.title")} detail={<p role="status">{t("parcel.loading")}</p>} />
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
    const target = opener.current?.isConnected ? opener.current : page.current;
    target?.focus();
  };
  const { canCancel, canRequestReturn } = screen;

  return (
    <div ref={page} tabIndex={-1} className={styles.page}>
      <PageHeader
        title={screen.code}
        detail={
          <div className={styles.standing}>
            <StatusTag domain="parcel" code={screen.status} />
            <span>{screen.bookedAt}</span>
            <AsOf at={state.value.asOf} staleAfter={staleAfter} onRefresh={reload} />
          </div>
        }
        action={<BackToList />}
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
        <Notice
          tone="done"
          Icon={CheckCircleFilled}
          title={t(`${done}.done.title`)}
          body={t(`${done}.done.body`)}
        />
      ) : null}
      <Facts screen={screen} />
      <div className={styles.columns}>
        <div className={styles.column}>
          <Section title={t("parcel.timeline")}>
            <Timeline entries={screen.timeline} hasEarlier={screen.hasEarlierHandoffs} />
          </Section>
          <RecipientSection screen={screen} />
          {screen.placeToKeep && place.isOffered ? (
            <PlaceSection place={place} name={screen.placeToKeep} />
          ) : null}
        </div>
        <div className={styles.column}>
          <Section title={t("parcel.parcel")}>
            <DetailList items={screen.contents} />
          </Section>
          <Section title={t("parcel.price")}>
            <DetailList amounts items={screen.price} />
          </Section>
          <PayOnDeliverySection amount={screen.payOnDelivery} />
        </div>
      </div>
      {canCancel || canRequestReturn ? (
        <div className={styles.actions}>
          {canRequestReturn ? (
            <Button onClick={() => start("return")}>{t("return.open")}</Button>
          ) : null}
          {canCancel ? (
            <Button danger onClick={() => start("cancel")}>
              {t("cancel.open")}
            </Button>
          ) : null}
        </div>
      ) : null}
      <ParcelActionDialog dialog={dialog} action="cancel" onClosed={returnFocus} />
      <ParcelActionDialog dialog={dialog} action="return" onClosed={returnFocus} />
    </div>
  );
}
