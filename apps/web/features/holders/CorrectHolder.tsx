"use client";

import { TeamOutlined, WarningOutlined } from "@ant-design/icons";
import { Button, Checkbox, Input } from "antd";
import { useCallback, useState } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { Field } from "../../components/Field";
import { Notice } from "../../components/Notice";
import { ProblemText } from "../../components/ProblemText";
import { Section } from "../../components/Section";
import { AskedPhone } from "../../components/staff/AskedPhone";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { NoteField } from "../../components/staff/NoteField";
import { OffWhy } from "../../components/staff/OffWhy";
import { Options } from "../../components/staff/Options";
import { OwnParcelNote } from "../../components/staff/OwnParcelNote";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { useDecision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useNote } from "../../components/staff/useNote";
import { useRecord } from "../../components/staff/useRecord";
import { momentWords } from "../../components/staff/words";
import { StatusTag } from "../../components/StatusTag";
import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { formatTrackingNumber } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { hasEnded } from "../../lib/status/parcelStates";
import { approvalHref, parcelHref } from "../../lib/navigation/staffPaths";
import { problemHref } from "../problems/model";
import { HolderNow } from "../staff-parcel/StaffParcel";
import { holderNow, isUnsettled } from "../staff-parcel/model";
import { ChoiceField } from "./ChoiceField";
import { describeParty } from "../parcel-detail/model";
import {
  choiceWords,
  correctableTo,
  isDeniedAndStands,
  lastCertain,
  momentOf,
  notBefore,
} from "./model";
import { StillThere } from "./StillThere";
import {
  type HolderFacts,
  type HolderKind,
  type HoldersPort,
  WAYS_TO_KNOW,
  type WayToKnow,
  type WrittenCorrection,
} from "./port";

/** The server takes 1000 letters, and how it is known stands in front. */
const LONGEST_NOTE = 900;
const SETTLED_PAYMENT = new Set(["CONFIRMED", "WAIVED"]);

interface FormProps {
  facts: HolderFacts;
  port: Pick<HoldersPort, "write" | "contact">;
  kinds: readonly HolderKind[];
  onAsked: (approvalId: string) => void;
}

function CorrectionForm({ facts, port, kinds, onAsked }: FormProps) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const now = useNow();
  const { online, isMe } = useStaff();
  const { story, places, hasEveryPlace } = facts;
  const { parcel } = story;
  const here = `parcel:${parcel.id}:correct`;
  const [kept, setKind] = useKept<HolderKind | null>(`${here}:kind`, null);
  const [placeId, setPlaceId] = useKept<string | null>(`${here}:place`, null);
  const [riderId, setRiderId] = useKept<string | null>(`${here}:rider`, null);
  const [day, setDay] = useKept(`${here}:day`, "");
  const [time, setTime] = useKept(`${here}:time`, "");
  const [how, setHow] = useKept<WayToKnow | null>(`${here}:how`, null);
  const [hasAskedBuyer, setHasAskedBuyer] = useState(false);
  const [isLastWrong, setIsLastWrong] = useState(false);
  const note = useNote(here);
  const [isAsked, setIsAsked] = useState(false);
  const [ready, setReady] = useState<WrittenCorrection | null>(null);
  const asking = useDecision<WrittenCorrection, { approvalId: string }>({
    step: `${here}:ask`,
    write: port.write,
    record: null,
    onDone: ({ approvalId }) => {
      note.clear();
      onAsked(approvalId);
    },
  });

  const kind = kinds.find((one) => one === kept) ?? null;
  const riders = facts.riders?.filter(({ id }) => !isMe(id)) ?? null;
  const place = places.find(({ id }) => id === placeId) ?? null;
  const rider = riders?.find(({ id }) => id === riderId) ?? null;
  const last = lastCertain(parcel);
  const typed = momentOf(day, time);
  const at =
    typed === null
      ? null
      : notBefore(notBefore(typed, parcel.bookedAt), last?.occurredAt ?? parcel.bookedAt);
  const isBeforeLast = at !== null && last !== null && at < last.occurredAt;
  const whenProblem =
    at === null
      ? "holder.when.missing"
      : at > now
        ? "holder.when.future"
        : at < parcel.bookedAt
          ? "holder.when.early"
          : null;
  const chosen = kind === "LOCATION" ? place : kind === "RIDER" ? rider : null;
  const to =
    kind === "LOCATION" || kind === "RIDER"
      ? chosen && { kind, id: chosen.id }
      : kind === "RECIPIENT"
        ? { kind, id: parcel.id }
        : kind === "SELLER" && facts.sellerId
          ? { kind, id: facts.sellerId }
          : null;
  const toName =
    kind === "RECIPIENT"
      ? t("party.recipient")
      : kind === "SELLER"
        ? t("party.seller")
        : chosen
          ? choiceWords(chosen, kind === "LOCATION" ? places : (riders ?? []), messages)
          : "";
  const from = holderNow(parcel, messages).name;
  const needsPayment =
    kind === "RECIPIENT" &&
    parcel.payOnDelivery !== null &&
    !SETTLED_PAYMENT.has(parcel.payOnDeliveryStatus ?? "");

  const review = () => {
    setIsAsked(true);
    const said = note.checked();
    const isMissingBuyer = kind === "RECIPIENT" && !hasAskedBuyer;
    if (!to || at === null || whenProblem || !how || said === null || isMissingBuyer) return;
    if (isBeforeLast && !isLastWrong) return;
    const evidence = t("holder.evidence.said", { how: t(`holder.how.${how}`), note: said });
    setReady({
      ...{ parcelId: parcel.id, to, happenedAt: at, evidence, hasAskedBuyer },
      correctsLastHandoff: isBeforeLast,
    });
    asking.open();
  };

  return (
    <>
      <DecisionNews
        decision={asking}
        done={{ title: t("story.asked.title"), body: t("story.asked.body") }}
      />
      <Section title={t("holder.who")}>
        <Options
          legend={t("holder.who.legend")}
          value={kind}
          options={kinds.map((value) => ({
            value,
            label: t(`holder.kind.${value}`),
            help: t(`holder.kind.${value}.help`),
          }))}
          problem={isAsked && !kind ? t("holder.kind.problem") : null}
          onChange={setKind}
        />
        {facts.sellerId === null && correctableTo(parcel).includes("SELLER") ? (
          <OffWhy>{t("holder.seller.unknown")}</OffWhy>
        ) : null}
        {kind === "LOCATION" ? (
          places.length === 0 ? (
            <OffWhy>{t("holder.place.none")}</OffWhy>
          ) : (
            <>
              <ChoiceField
                label={t("holder.place")}
                choices={places}
                value={place?.id ?? null}
                problem={isAsked && !place ? t("holder.choose.problem") : null}
                onChange={setPlaceId}
              />
              {hasEveryPlace ? null : <OffWhy>{t("holder.place.limited")}</OffWhy>}
            </>
          )
        ) : null}
        {kind === "RIDER" ? (
          riders === null ? (
            <OffWhy>{t("holder.rider.unread")}</OffWhy>
          ) : riders.length === 0 ? (
            <OffWhy>{t("holder.rider.none")}</OffWhy>
          ) : (
            <ChoiceField
              label={t("holder.rider")}
              choices={riders}
              value={rider?.id ?? null}
              problem={isAsked && !rider ? t("holder.choose.problem") : null}
              onChange={setRiderId}
            />
          )
        ) : null}
        {kind === "RIDER" && rider?.canFetchCodes === false ? (
          <Notice
            tone="neutral"
            Icon={WarningOutlined}
            title={t("rider.noPhone.title")}
            body={t("holder.rider.noPhone")}
          />
        ) : null}
        {kind === "RIDER" && facts.riders?.some(({ id }) => isMe(id)) ? (
          <OffWhy>{t("holder.rider.own")}</OffWhy>
        ) : null}
        {kind === "RECIPIENT" ? (
          <div className={styles.stack}>
            <AskedPhone parcelId={parcel.id} read={port.contact} />
            <Checkbox
              className={styles.option ?? ""}
              checked={hasAskedBuyer}
              onChange={(event) => setHasAskedBuyer(event.target.checked)}
            >
              <span className={styles.strong}>{t("holder.buyer.asked")}</span>
              <br />
              {t("holder.buyer.asked.help")}
            </Checkbox>
            {isAsked && !hasAskedBuyer ? (
              <ProblemText>{t("holder.buyer.asked.problem")}</ProblemText>
            ) : null}
          </div>
        ) : null}
        {needsPayment ? (
          <Notice
            tone="attention"
            Icon={WarningOutlined}
            title={t("holder.buyer.pay.title")}
            body={t("holder.buyer.pay.body")}
          />
        ) : null}
      </Section>
      <Section title={t("holder.when")}>
        <p className={styles.quiet}>{t("holder.when.hint")}</p>
        <Field
          label={t("holder.when.day")}
          problem={isAsked && whenProblem ? t(whenProblem) : null}
        >
          {(control) => (
            <Input
              {...control}
              type="date"
              value={day}
              onChange={(event) => setDay(event.target.value)}
            />
          )}
        </Field>
        <Field label={t("holder.when.time")}>
          {(control) => (
            <Input
              {...control}
              type="time"
              value={time}
              onChange={(event) => setTime(event.target.value)}
            />
          )}
        </Field>
        {isBeforeLast && !whenProblem ? (
          <div className={styles.stack}>
            <Notice
              tone="attention"
              Icon={WarningOutlined}
              title={t("holder.last.title")}
              body={t("holder.last.body", {
                from: describeParty(last.from, messages),
                to: describeParty(last.to, messages),
                when: momentWords(last.occurredAt, format, messages),
              })}
            />
            <Checkbox
              className={styles.option ?? ""}
              checked={isLastWrong}
              onChange={(event) => setIsLastWrong(event.target.checked)}
            >
              <span className={styles.strong}>{t("holder.last.wrong")}</span>
              <br />
              {t("holder.last.wrong.help")}
            </Checkbox>
            {isAsked && !isLastWrong ? <ProblemText>{t("holder.last.problem")}</ProblemText> : null}
          </div>
        ) : null}
      </Section>
      <Section title={t("holder.proof")}>
        <Options
          legend={t("holder.how")}
          value={how}
          options={WAYS_TO_KNOW.map((value) => ({ value, label: t(`holder.how.${value}`) }))}
          problem={isAsked && !how ? t("holder.how.problem") : null}
          onChange={setHow}
        />
        <NoteField
          label={t("holder.evidence")}
          value={note.value}
          problem={note.problem}
          longest={LONGEST_NOTE}
          onChange={note.onChange}
        />
        <div>
          <Button type="primary" disabled={!online} onClick={review}>
            {t("staff.save")}
          </Button>
        </div>
      </Section>
      <DecisionDialog
        decision={asking}
        title={t("holder.ask.title", { to: toName })}
        lookAt="/approvals"
        consequence={{
          changes: [
            t("holder.ask.change"),
            t("holder.ask.then", { to: toName, from }),
            ...(isBeforeLast ? [t("holder.ask.last")] : []),
          ],
          stays: [t("holder.ask.stay", { from })],
          told: [t("story.ask.told")],
        }}
        safe={t("holder.ask.safe")}
        confirm={t("setting.ask")}
        onConfirm={() => {
          if (ready) asking.send(ready);
        }}
      />
    </>
  );
}

function WhyNot({ facts }: { facts: HolderFacts }) {
  const { t } = useLanguage();
  const { may } = useStaff();
  const { parcel } = facts.story;
  if (!may("custody_exceptions.resolve")) return <OffWhy>{t("holder.readOnly")}</OffWhy>;
  return <OffWhy>{t(hasEnded(parcel.status) ? "holder.ended" : "holder.notThisWay")}</OffWhy>;
}

export interface CorrectHolderProps {
  port: HoldersPort;
  parcelId: string;
  onAsked: (approvalId: string) => void;
}

/** One person writes down who really has a parcel. Nothing changes until a second one agrees. */
export function CorrectHolder({ port, parcelId, onAsked }: CorrectHolderProps) {
  const { t } = useLanguage();
  const { online, onLoaded, may } = useStaff();
  const load = useCallback(
    (signal: AbortSignal) => port.forCorrection(parcelId, signal),
    [port, parcelId],
  );
  const record = useRecord({ load, online, onLoaded });
  return (
    <RecordPage
      record={record}
      name={t("holder.title")}
      back={{ href: parcelHref(parcelId), label: t("rider.back") }}
      head={({ story }) => ({
        title: t("holder.title"),
        tag: <StatusTag domain="parcel" code={story.parcel.status} />,
        detail: (
          <p className={styles.strong}>{formatTrackingNumber(story.parcel.trackingNumber)}</p>
        ),
      })}
    >
      {(facts) => {
        const { story, waiting } = facts;
        const kinds = (may("custody_exceptions.resolve") ? correctableTo(story.parcel) : []).filter(
          (one) => one !== "SELLER" || facts.sellerId !== null,
        );
        const canPutBack = may("custody_exceptions.resolve") && isDeniedAndStands(story.ourWord);
        const [first] = waiting ?? [];
        const problem = (story.problems ?? []).find(isUnsettled);
        return (
          <>
            <p>{t("holder.intro")}</p>
            <HolderNow story={story} />
            {kinds.length === 0 && !canPutBack ? (
              <WhyNot facts={facts} />
            ) : first ? (
              <Notice
                tone="attention"
                Icon={TeamOutlined}
                title={t("holder.waiting.title")}
                body={t(first.isAgreed ? "holder.waiting.agreed" : "holder.waiting.body")}
                action={
                  <ButtonLink type="primary" href={approvalHref(first.approvalId)}>
                    {t("story.asked.open")}
                  </ButtonLink>
                }
              />
            ) : canPutBack ? (
              <>
                <OwnParcelNote />
                <StillThere facts={facts} port={port} onAsked={onAsked} />
              </>
            ) : (
              <>
                {problem ? (
                  <Notice
                    tone="attention"
                    Icon={WarningOutlined}
                    title={t("holder.problem.title")}
                    body={t("holder.problem.body")}
                    action={
                      <ButtonLink href={problemHref(problem.id)}>{t("story.open.open")}</ButtonLink>
                    }
                  />
                ) : null}
                {waiting === null ? <OffWhy>{t("holder.waiting.unread")}</OffWhy> : null}
                <OwnParcelNote />
                <CorrectionForm facts={facts} port={port} kinds={kinds} onAsked={onAsked} />
              </>
            )}
          </>
        );
      }}
    </RecordPage>
  );
}
