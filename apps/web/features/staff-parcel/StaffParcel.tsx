"use client";

import { CalendarOutlined, TeamOutlined, WarningOutlined } from "@ant-design/icons";
import dynamic from "next/dynamic";
import { useCallback, useMemo, useState } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { DetailList } from "../../components/DetailList";
import { Notice } from "../../components/Notice";
import { Section } from "../../components/Section";
import { AskedPhone, type ReadContact } from "../../components/staff/AskedPhone";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { NoteField } from "../../components/staff/NoteField";
import { OffWhy } from "../../components/staff/OffWhy";
import { OwnParcelNote } from "../../components/staff/OwnParcelNote";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { useDecision } from "../../components/staff/useDecision";
import { useNote } from "../../components/staff/useNote";
import { useRecord } from "../../components/staff/useRecord";
import { momentWords, type Words } from "../../components/staff/words";
import { StatusTag } from "../../components/StatusTag";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { placeLine } from "../../lib/format/place";
import { formatMoney, formatTrackingNumber } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { FIND_PATH } from "../../lib/navigation/entries";
import { approvalHref } from "../../lib/navigation/staffPaths";
import { problemHref } from "../problems/model";
import { type CodeDecisions, CodeDialogs, CodesNow } from "./CodeSteps";
import { holderNow, isUnsettled, sellerName, storyEvents } from "./model";
import type { CodeRecord, ParcelStory, StaffParcelPort } from "./port";
import { Story } from "./Story";
import { SendBackDialog, SendBackNews, WhatYouCan } from "./WhatYouCan";

/** Kept out of the first download, because few deliveries rest on our word. */
const OurWord = dynamic(() => import("./OurWord").then((one) => one.OurWord));

export interface StaffParcelProps {
  port: StaffParcelPort;
  parcelId: string;
  /** An approval of two people that waits to be used here. It comes from the address. */
  approvalId: string | null;
}

function destinationWords({ parcel }: ParcelStory, { t }: Words): string {
  const { address, place, name, kind } = parcel.destination;
  const parts = address ? [address.text, address.landmark] : [name, place?.area];
  const kinds = {
    DOOR: "destination.door",
    POINT: "destination.point",
    LOCKER: "destination.locker",
  } as const;
  return placeLine(t(kinds[kind]), ...parts);
}

/** What this parcel is. Also shown to whoever has to approve something about it. */
export function ParcelFacts({
  story,
  readContact,
}: {
  story: ParcelStory;
  readContact: ReadContact;
}) {
  const messages = useLanguage();
  const { t } = messages;
  const { parcel } = story;
  return (
    <>
      <Section title={t("story.recipient")}>
        <DetailList
          items={[
            { label: t("story.recipient.name"), value: parcel.recipient.name },
            {
              label: t("story.recipient.phone"),
              value: <AskedPhone parcelId={parcel.id} read={readContact} />,
            },
            { label: t("story.where"), value: destinationWords(story, messages) },
          ]}
        />
        <p className={styles.quiet}>{t("staff.readRecorded")}</p>
      </Section>
      <Section title={t("story.seller")}>
        <DetailList
          items={[
            {
              label: t("story.seller.name"),
              value:
                sellerName(parcel) ??
                t(parcel.hasEarlierHandoffs ? "staff.notKnown" : "story.seller.unknown"),
            },
            { label: t("story.goods"), value: parcel.contents },
            {
              label: t("story.value"),
              value: parcel.declaredValue ? formatMoney(parcel.declaredValue) : t("staff.notKnown"),
            },
            { label: t("story.price"), value: formatMoney(parcel.price.total) },
            ...(parcel.payOnDelivery
              ? [
                  {
                    label: t("story.toPay"),
                    value: (
                      <span className={styles.line}>
                        {formatMoney(parcel.payOnDelivery)}
                        {parcel.payOnDeliveryStatus ? (
                          <StatusTag domain="payOnDelivery" code={parcel.payOnDeliveryStatus} />
                        ) : null}
                      </span>
                    ),
                  },
                ]
              : []),
          ]}
        />
      </Section>
    </>
  );
}

export function HolderNow({ story }: { story: ParcelStory }) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const { parcel } = story;
  const { name, since } = holderNow(parcel, messages);
  const { pickupDeadline, deadlinePausedSince } = parcel;
  return (
    <Section title={t("story.holder")}>
      <p className={styles.strong}>
        {t("story.holder.since", { name, when: momentWords(since, format, messages) })}
      </p>
      {deadlinePausedSince !== null || pickupDeadline !== null ? (
        <p className={styles.point}>
          <CalendarOutlined aria-hidden />
          <span>
            {`${t("story.deadline")}: ${
              deadlinePausedSince !== null
                ? t("story.deadline.paused", {
                    when: momentWords(deadlinePausedSince, format, messages),
                  })
                : momentWords(pickupDeadline ?? 0, format, messages)
            }`}
          </span>
        </p>
      ) : null}
      <p className={styles.quiet}>{t("story.holder.record")}</p>
    </Section>
  );
}

/** What the story leaves out, so that nobody takes silence for an answer. */
export function StoryLimits({ story }: { story: ParcelStory }) {
  const { t } = useLanguage();
  const { may } = useStaff();
  const { parcel, codes, problems } = story;
  return (
    <>
      {parcel.hasEarlierHandoffs ? <OffWhy>{t("story.earlier")}</OffWhy> : null}
      {codes?.hasMore ? <OffWhy>{t("story.moreCodes")}</OffWhy> : null}
      {codes === null && may("access_grants.manage") ? (
        <OffWhy>{t("story.codesUnread")}</OffWhy>
      ) : null}
      {problems === null && may("custody_exceptions.read") ? (
        <OffWhy>{t("story.problemsUnread")}</OffWhy>
      ) : null}
      <OffWhy>{t("story.notHere")}</OffWhy>
    </>
  );
}

const codesPrint = (story: ParcelStory | null) =>
  story?.codes ? story.codes.items.reduce((sum, { version }) => sum + 1_000 + version, 0) : null;

export function StaffParcel({ port, parcelId, approvalId }: StaffParcelProps) {
  const messages = useLanguage();
  const { t, plural } = messages;
  const format = useTimeFormat();
  const { online, onLoaded, may } = useStaff();
  const mayAct = may("access_grants.manage") || may("parcels.return") || may("parcels.dispatch");
  const load = useCallback((signal: AbortSignal) => port.load(parcelId, signal), [port, parcelId]);
  const record = useRecord({ load, online, onLoaded });
  const { state } = record;
  const story = state.kind === "ready" ? state.value : null;
  const events = useMemo(
    () => (story ? storyEvents(story, messages, format) : []),
    [story, messages, format],
  );
  const [chosen, setChosen] = useState<CodeRecord | null>(null);
  const [asked, setAsked] = useState<string | null>(null);
  const note = useNote(`parcel:${parcelId}:care`);
  const onAsked = ({ approvalId: id }: { approvalId: string }) => setAsked(id);
  const sendAgain = useDecision({
    step: `parcel:${parcelId}:sendAgain`,
    write: port.sendAgain,
    record,
    version: null,
  });
  const replace = useDecision({
    step: `parcel:${parcelId}:replace`,
    write: port.replace,
    record,
    version: codesPrint(story),
  });
  const askTwo = useDecision({
    step: `parcel:${parcelId}:askTwo`,
    write: port.askSecond,
    record,
    version: null,
    onDone: onAsked,
  });
  const takeIn = useDecision({
    step: `parcel:${parcelId}:takeIn`,
    write: port.askSecond,
    record,
    version: null,
    onDone: onAsked,
  });
  const sendBack = useDecision({
    step: `parcel:${parcelId}:sendBack`,
    write: port.sendBack,
    record,
  });
  const never = useDecision({
    step: `parcel:${parcelId}:never`,
    write: port.neverGotIt,
    record,
    version: story?.ourWord ? Number(story.ourWord.said !== null) : null,
  });
  const decisions: CodeDecisions = {
    chosen,
    choose: setChosen,
    sendAgain,
    replace,
    askTwo,
    approvalId,
  };

  return (
    <RecordPage
      record={record}
      name={t("story.name")}
      back={{ href: FIND_PATH, label: t("nav.find") }}
      head={({ parcel }) => ({
        title: formatTrackingNumber(parcel.trackingNumber),
        tag: <StatusTag domain="parcel" code={parcel.status} />,
      })}
    >
      {(current) => {
        const { parcel, problems } = current;
        const open = (problems ?? []).filter(isUnsettled);
        const isLastUnconfirmed = parcel.handoffs.at(-1)?.isUnconfirmed ?? false;
        return (
          <>
            {asked ? (
              <Notice
                tone="attention"
                Icon={TeamOutlined}
                title={t("story.asked.title")}
                body={t("story.asked.body")}
                action={<ButtonLink href={approvalHref(asked)}>{t("story.asked.open")}</ButtonLink>}
              />
            ) : null}
            <DecisionNews
              decision={sendAgain}
              done={{ title: t("story.again.done.title"), body: t("story.again.done.body") }}
            />
            <DecisionNews
              decision={replace}
              done={{ title: t("story.replace.done.title"), body: t("story.replace.done.body") }}
            />
            <SendBackNews decision={sendBack} />
            {[askTwo, takeIn].map((decision, index) =>
              decision.lost ? (
                <DecisionNews
                  key={index === 0 ? "code" : "care"}
                  decision={decision}
                  done={{ title: t("story.asked.title"), body: t("story.asked.body") }}
                />
              ) : null,
            )}
            {open[0] ? (
              <Notice
                tone="attention"
                Icon={WarningOutlined}
                title={plural("story.open.title", open.length)}
                body={t("story.open.body")}
                action={
                  <ButtonLink href={problemHref(open[0].id)}>{t("story.open.open")}</ButtonLink>
                }
              />
            ) : null}
            {current.ourWord ? (
              <OurWord parcelId={parcel.id} word={current.ourWord} never={never} />
            ) : null}
            {isLastUnconfirmed ? (
              <Notice
                tone="unknown"
                Icon={WarningOutlined}
                title={t("story.unconfirmed.title")}
                body={t("story.unconfirmed.body")}
              />
            ) : null}
            <div className={styles.columns}>
              <div className={styles.main}>
                <HolderNow story={current} />
                {mayAct ? <OwnParcelNote /> : null}
                <CodesNow story={current} decisions={decisions} />
                <WhatYouCan story={current} sendBack={sendBack} onTakeIn={takeIn.open} />
              </div>
              <div className={styles.aside}>
                <ParcelFacts story={current} readContact={port.contact} />
              </div>
            </div>
            <Section title={t("story.title")}>
              <Story events={events} />
              <StoryLimits story={current} />
            </Section>
            <CodeDialogs
              key={chosen?.id}
              decisions={decisions}
              trackingNumber={formatTrackingNumber(parcel.trackingNumber)}
            />
            <SendBackDialog story={current} decision={sendBack} />
            <DecisionDialog
              decision={takeIn}
              title={t("story.takeIn.title")}
              consequence={{
                changes: [t("story.takeIn.change")],
                stays: [t("story.takeIn.stay")],
                told: [t("story.ask.told")],
              }}
              safe={t("story.ask.safe")}
              confirm={t("story.ask.confirm")}
              lookAt="/approvals"
              onConfirm={() => {
                const reason = note.checked();
                if (reason !== null) {
                  takeIn.send({ kind: "take_custody", subjectId: parcel.id, reason });
                }
              }}
            >
              <NoteField
                label={t("story.takeIn.why")}
                value={note.value}
                problem={note.problem}
                onChange={note.onChange}
              />
            </DecisionDialog>
          </>
        );
      }}
    </RecordPage>
  );
}
