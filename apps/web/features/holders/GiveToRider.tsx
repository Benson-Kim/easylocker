"use client";

import { WarningOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useCallback, useState } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { Notice } from "../../components/Notice";
import { Section } from "../../components/Section";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { OffWhy } from "../../components/staff/OffWhy";
import { OwnParcelNote } from "../../components/staff/OwnParcelNote";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { useDecision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useRecord } from "../../components/staff/useRecord";
import { StatusTag } from "../../components/StatusTag";
import { formatTrackingNumber } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { parcelHref } from "../../lib/navigation/staffPaths";
import { HolderNow } from "../staff-parcel/StaffParcel";
import { ChoiceField } from "./ChoiceField";
import { canGiveToRider, choiceWords } from "./model";
import type { HolderFacts, HoldersPort, RiderGiven } from "./port";

export interface GiveToRiderProps {
  port: HoldersPort;
  parcelId: string;
}

export function GiveToRider({ port, parcelId }: GiveToRiderProps) {
  const messages = useLanguage();
  const { t } = messages;
  const { online, onLoaded, may, isMe } = useStaff();
  const load = useCallback(
    (signal: AbortSignal) => port.forRider(parcelId, signal),
    [port, parcelId],
  );
  const record = useRecord<HolderFacts>({ load, online, onLoaded });
  const [riderId, setRiderId] = useKept<string | null>(`parcel:${parcelId}:rider`, null);
  const [isAsked, setIsAsked] = useState(false);
  const giving = useDecision<RiderGiven, unknown>({
    step: `parcel:${parcelId}:give`,
    write: port.giveToRider,
    record,
  });
  const back = { href: parcelHref(parcelId), label: t("rider.back") };
  return (
    <RecordPage
      record={record}
      name={t("rider.title")}
      back={back}
      head={({ story }) => ({
        title: t("rider.title"),
        tag: <StatusTag domain="parcel" code={story.parcel.status} />,
        detail: (
          <p className={styles.strong}>{formatTrackingNumber(story.parcel.trackingNumber)}</p>
        ),
      })}
    >
      {({ story, riders: everyone, version }) => {
        const riders = everyone?.filter(({ id }) => !isMe(id)) ?? null;
        const rider = riders?.find(({ id }) => id === riderId) ?? null;
        const hasNoPhone = rider?.canFetchCodes === false;
        const name = rider ? choiceWords(rider, riders ?? [], messages) : "";
        return (
          <>
            <DecisionNews
              decision={giving}
              done={{ title: t("rider.done.title"), body: t("rider.done.body") }}
            />
            <p>{t("rider.intro")}</p>
            <HolderNow story={story} />
            {!may("parcels.dispatch") ? (
              <OffWhy>{t("rider.readOnly")}</OffWhy>
            ) : !canGiveToRider(story.parcel) ? (
              <OffWhy>{t("rider.notNow")}</OffWhy>
            ) : riders === null ? (
              <OffWhy>{t("holder.rider.unread")}</OffWhy>
            ) : riders.length === 0 ? (
              <OffWhy>{t("holder.rider.none")}</OffWhy>
            ) : (
              <Section title={t("holder.rider")}>
                <ChoiceField
                  label={t("holder.kind.RIDER")}
                  choices={riders}
                  value={rider?.id ?? null}
                  problem={
                    !isAsked
                      ? null
                      : hasNoPhone
                        ? t("rider.noPhone.problem")
                        : rider
                          ? null
                          : t("holder.choose.problem")
                  }
                  onChange={setRiderId}
                />
                {everyone?.some(({ id }) => isMe(id)) ? <OffWhy>{t("rider.own")}</OffWhy> : null}
                {hasNoPhone ? (
                  <Notice
                    tone="attention"
                    Icon={WarningOutlined}
                    title={t("rider.noPhone.title")}
                    body={t("rider.noPhone.body")}
                  />
                ) : null}
                <OwnParcelNote />
                <div className={styles.actions}>
                  <Button
                    type="primary"
                    disabled={!online}
                    onClick={() => {
                      setIsAsked(true);
                      if (rider && !hasNoPhone) giving.open();
                    }}
                  >
                    {t("staff.save")}
                  </Button>
                  <ButtonLink href={back.href}>{back.label}</ButtonLink>
                </div>
              </Section>
            )}
            <DecisionDialog
              decision={giving}
              title={t("rider.ask.title", { name })}
              consequence={{
                changes: [t("rider.ask.change", { name })],
                stays: [t("rider.ask.stay")],
                told: [t("rider.ask.told")],
              }}
              safe={t("rider.ask.safe")}
              confirm={t("rider.ask.confirm")}
              onConfirm={() => {
                if (rider) giving.send({ parcelId, version, riderId: rider.id });
              }}
            />
          </>
        );
      }}
    </RecordPage>
  );
}
