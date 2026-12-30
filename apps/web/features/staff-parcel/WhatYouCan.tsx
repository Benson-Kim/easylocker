"use client";

import { Button } from "antd";
import { useState } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { Section } from "../../components/Section";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { OffWhy } from "../../components/staff/OffWhy";
import { Options } from "../../components/staff/Options";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import type { Decision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { correctHref, riderHref } from "../../lib/navigation/staffPaths";
import { canGiveToRider, correctableTo, isUnderWay, isWaiting } from "../holders/model";
import { canTakeIn, isGoingBack } from "./model";
import {
  type ParcelStory,
  SEND_BACK_REASONS,
  type SendBackReason,
  type StaffParcelPort,
} from "./port";

type SendBack = Decision<Parameters<StaffParcelPort["sendBack"]>[0]>;

/** What became of sending it back, above the record. */
export function SendBackNews({ decision }: { decision: SendBack }) {
  const { t } = useLanguage();
  const { may } = useStaff();
  const next = may("parcels.dispatch") ? "" : ` ${t("sendBack.done.ask")}`;
  return (
    <DecisionNews
      decision={decision}
      done={{ title: t("sendBack.done.title"), body: `${t("sendBack.done.body")}${next}` }}
    />
  );
}

export interface WhatYouCanProps {
  story: ParcelStory;
  sendBack: SendBack;
  onTakeIn: () => void;
}

/** The steps about the whole parcel. The server decides each of them again. */
export function WhatYouCan({ story, sendBack, onTakeIn }: WhatYouCanProps) {
  const { t } = useLanguage();
  const { may, online } = useStaff();
  const { parcel } = story;
  const mayReturn = may("parcels.return");
  const canCorrect = may("custody_exceptions.resolve") && correctableTo(parcel).length > 0;
  const canSendBack = mayReturn && parcel.canRequestReturn;
  const canGive = may("parcels.dispatch") && canGiveToRider(parcel);
  const canAskCare = may("custody.take") && may("approvals.decide") && canTakeIn(parcel);
  const isPlanned = isGoingBack(story);
  const whyNotBack =
    mayReturn && !canSendBack && (isPlanned || isUnderWay(parcel))
      ? t(isPlanned ? "sendBack.planned" : isWaiting(parcel) ? "sendBack.waits" : "sendBack.notYet")
      : null;
  if (!canCorrect && !canSendBack && !canGive && !canAskCare && !whyNotBack) return null;
  return (
    <Section title={t("story.can")}>
      {canGive || canCorrect || canSendBack || canAskCare ? (
        <div className={styles.actions}>
          {canGive ? <ButtonLink href={riderHref(parcel.id)}>{t("rider.open")}</ButtonLink> : null}
          {canCorrect ? (
            <ButtonLink href={correctHref(parcel.id)}>{t("holder.open")}</ButtonLink>
          ) : null}
          {canSendBack ? (
            <Button disabled={!online} onClick={sendBack.open}>
              {t("sendBack.open")}
            </Button>
          ) : null}
          {canAskCare ? (
            <Button disabled={!online} onClick={onTakeIn}>
              {t("story.takeIn")}
            </Button>
          ) : null}
        </div>
      ) : null}
      {whyNotBack ? <OffWhy>{whyNotBack}</OffWhy> : null}
    </Section>
  );
}

export function SendBackDialog({ story, decision }: { story: ParcelStory; decision: SendBack }) {
  const { t } = useLanguage();
  const { id, payOnDeliveryStatus } = story.parcel;
  const [reason, setReason] = useKept<SendBackReason | null>(`parcel:${id}:sendBack`, null);
  const [isMissing, setIsMissing] = useState(false);
  return (
    <DecisionDialog
      decision={decision}
      title={t("sendBack.title")}
      consequence={{
        changes: [
          t("sendBack.change.buyer"),
          t("sendBack.change.seller"),
          ...(payOnDeliveryStatus === "CONFIRMED" ? [t("sendBack.change.paid")] : []),
        ],
        stays: [t("sendBack.stay")],
        told: [t("sendBack.told")],
      }}
      safe={t("sendBack.safe")}
      confirm={t("sendBack.confirm")}
      onConfirm={() => {
        setIsMissing(reason === null);
        if (reason) decision.send({ parcelId: id, version: story.version, reason });
      }}
    >
      <Options
        legend={t("sendBack.why")}
        value={reason}
        options={SEND_BACK_REASONS.map((value) => ({
          value,
          label: t(`sendBack.reason.${value}`),
        }))}
        problem={isMissing ? t("story.choose") : null}
        onChange={setReason}
      />
    </DecisionDialog>
  );
}
