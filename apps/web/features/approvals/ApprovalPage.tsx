"use client";

import { CheckOutlined, CloseOutlined, WarningOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useCallback, useMemo } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { DetailList } from "../../components/DetailList";
import { Notice } from "../../components/Notice";
import { ManyParcels } from "../../components/RefreshFailed";
import { Section } from "../../components/Section";
import type { ReadContact } from "../../components/staff/AskedPhone";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { OffWhy } from "../../components/staff/OffWhy";
import { OldAndNew } from "../../components/staff/OldAndNew";
import { OwnParcelNote } from "../../components/staff/OwnParcelNote";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { isTenfold } from "../../components/staff/tenfold";
import { isRefusedAs } from "../../components/staff/trouble";
import { useDecision } from "../../components/staff/useDecision";
import { useRecord } from "../../components/staff/useRecord";
import { Versus } from "../../components/staff/Versus";
import { momentWords, type Words } from "../../components/staff/words";
import { useNow } from "../../lib/clock/ClockProvider";
import { openingHoursLines } from "../../lib/format/openingHours";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { placeLine } from "../../lib/format/place";
import { formatTrackingNumber } from "../../lib/format/values";
import "../../lib/i18n/ourWord";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { parcelHref, placeHref, settingHref } from "../../lib/navigation/staffPaths";
import { canAgree } from "../people/model";
import { lastCertain, sideWords } from "../holders/model";
import { missingWords } from "../places/words";
import { comparedSides, problemHref, problemTitle, recordFacts } from "../problems/model";
import { dayWords } from "../settings/History";
import { sizeOf, valueWords } from "../settings/model";
import { storyEvents } from "../staff-parcel/model";
import type { ParcelStory } from "../staff-parcel/port";
import { HolderNow, ParcelFacts, StoryLimits } from "../staff-parcel/StaffParcel";
import { Story } from "../staff-parcel/Story";
import { CorrectionEvidence } from "./CorrectionEvidence";
import { hasMovedSince, requestTitle, whyNotApprove } from "./model";
import { whoWords } from "./personWords";
import { RoleEvidence } from "./RoleEvidence";
import type {
  Answer,
  ApprovalsPort,
  CorrectionStep,
  Evidence,
  PlaceFacts,
  RequestDetails,
  RequestGroup,
  SettingFacts,
} from "./port";
import { RequestTag } from "./RequestTag";

export interface ApprovalPageProps {
  port: ApprovalsPort;
  group: RequestGroup;
  requestId: string;
}

interface ParcelEvidenceProps {
  story: ParcelStory;
  readContact: ReadContact;
}

function ParcelEvidence({ story, readContact }: ParcelEvidenceProps) {
  const messages = useLanguage();
  const format = useTimeFormat();
  const { t } = messages;
  const events = useMemo(() => storyEvents(story, messages, format), [story, messages, format]);
  return (
    <>
      <p className={styles.strong}>{formatTrackingNumber(story.parcel.trackingNumber)}</p>
      <HolderNow story={story} />
      <ParcelFacts story={story} readContact={readContact} />
      <Section title={t("story.title")}>
        <Story events={events} />
        <StoryLimits story={story} />
        <ButtonLink href={parcelHref(story.parcel.id)}>{t("approval.evidence.parcel")}</ButtonLink>
      </Section>
    </>
  );
}

function PlaceEvidence({ place, missing }: { place: PlaceFacts; missing: readonly string[] }) {
  const messages = useLanguage();
  const { t, language } = messages;
  const hours = place.hours && openingHoursLines(place.hours, language);
  return (
    <>
      <Notice
        tone="attention"
        Icon={WarningOutlined}
        title={`${t("approval.evidence.missing")}: ${missingWords(missing, messages)}`}
        body={t("approval.evidence.missingWarn")}
      />
      <DetailList
        items={[
          {
            label: t("approval.evidence.address"),
            value: placeLine(place.address, place.landmark, place.area),
          },
          {
            label: t("approval.evidence.hours"),
            value: hours?.length
              ? hours.map(({ days, hours: open }) => <div key={days}>{`${days}: ${open}`}</div>)
              : t(hours ? "approval.evidence.noHours" : "staff.notKnown"),
          },
          {
            label: t("approval.evidence.terms"),
            value: place.terms
              ? t("approval.evidence.termsValue", {
                  parcels: place.terms.maxParcels,
                  days: place.terms.maxDays,
                })
              : t("staff.notKnown"),
          },
        ]}
      />
      <ButtonLink href={placeHref(place.id)}>{t("approval.evidence.open")}</ButtonLink>
    </>
  );
}

type AboutProblem = Extract<Evidence, { kind: "problem" }>;

/** What the refused record says beside what counts now, and the parcel it is about. */
function ProblemEvidence({
  problem,
  story,
  readContact,
}: AboutProblem & { readContact: ReadContact }) {
  const messages = useLanguage();
  const format = useTimeFormat();
  const { t } = messages;
  const compared = comparedSides(problem, messages, format);
  const [record] = problem.records;
  return (
    <>
      <p className={styles.question}>{problemTitle(problem, messages)}</p>
      {compared ? <Versus label={t("problem.compare")} {...compared} /> : null}
      {record ? (
        <DetailList items={recordFacts(record, messages, format, problem.placeNames)} />
      ) : null}
      <ButtonLink href={problemHref(problem.id)}>{t("approval.evidence.problem")}</ButtonLink>
      {story ? <ParcelEvidence story={story} readContact={readContact} /> : null}
    </>
  );
}

function SettingEvidence({ setting }: { setting: SettingFacts }) {
  const messages = useLanguage();
  const { t, language } = messages;
  const now = useNow();
  const { before, after, from } = setting;
  const [sizeBefore, sizeAfter] = [sizeOf(setting, before), sizeOf(setting, after)];
  const isUnlikely = sizeAfter !== null && isTenfold(sizeBefore, sizeAfter);
  return (
    <>
      <OldAndNew
        old={{ label: t("settings.now"), value: valueWords(before, setting, messages) }}
        next={{ label: t("setting.waiting.asked"), value: valueWords(after, setting, messages) }}
      />
      {isUnlikely ? (
        <Notice
          tone="attention"
          Icon={WarningOutlined}
          title={t(sizeAfter > (sizeBefore ?? 0) ? "staff.tenfold.more" : "staff.tenfold.less")}
          body={t("approval.setting.tenfold")}
        />
      ) : null}
      <DetailList
        items={[
          {
            label: t("setting.start"),
            value:
              from === null || from <= now ? t("setting.start.agreed") : dayWords(from, language),
          },
        ]}
      />
      <p lang="en">{setting.description}</p>
      <ButtonLink href={settingHref(setting.name)}>{t("approval.setting.open")}</ButtonLink>
    </>
  );
}

/** A planned day that has passed while the request waited counts as now. */
function settingChange(setting: SettingFacts, now: number, messages: Words): string {
  const { t, language } = messages;
  const next = valueWords(setting.after, setting, messages);
  if (setting.from === null || setting.from <= now) return t("setting.save.now", { next });
  const before = valueWords(setting.before, setting, messages);
  return t("setting.save.later", { date: dayWords(setting.from, language), next, before });
}

type Asked = Omit<Answer, "key">;

export function ApprovalPage({ port, group, requestId }: ApprovalPageProps) {
  const messages = useLanguage();
  const { t } = messages;
  const { online, onLoaded, isMe, may } = useStaff();
  const format = useTimeFormat();
  const now = useNow();
  const load = useCallback(
    (signal: AbortSignal) => port.load(group, requestId, signal),
    [port, group, requestId],
  );
  const record = useRecord<RequestDetails>({ load, online, onLoaded });
  const approve = useDecision<Asked, unknown>({
    step: `request:${requestId}:approve`,
    write: (answer, key) => port.approve(group, answer, key),
    record,
  });
  const decline = useDecision<Asked, unknown>({
    step: `request:${requestId}:decline`,
    write: (answer, key) => port.decline(group, answer, key),
    record,
  });
  const correct = useDecision<CorrectionStep, unknown>({
    step: `request:${requestId}:correct`,
    write: (correction, key) => port.correct(requestId, correction, key),
    record,
  });
  const when = (at: number) => momentWords(at, format, messages);

  return (
    <RecordPage
      record={record}
      name={t("approval.name")}
      back={{ href: "/approvals", label: t("nav.approvals") }}
      head={(request) => ({
        title: requestTitle(request, messages),
        tag: <RequestTag request={request} />,
      })}
    >
      {(request) => {
        const { id, version, about, status, evidence, endsAt, askedAt } = request;
        const isMine = request.askedBy !== null && isMe(request.askedBy);
        const isAboutMe = isRefusedAs(approve.problem, "not_for_yourself");
        const isRefused = isRefusedAs(approve.problem, "second_person_needed");
        const resolves = may("custody_exceptions.resolve");
        const off = whyNotApprove(request, isMine || isRefused, now, { isMe, resolves });
        const isOpen = status === "open" && off !== "over";
        const correction = evidence.kind === "correction" ? evidence.correction : null;
        const step = correction && { id: correction.id, version: correction.version };
        const answer = { id, version, ...(step ? { correction: step } : {}) };
        const taker = correction ? sideWords(correction.to, correction.names, messages) : "";
        const doneWords = correction
          ? {
              title: t("approval.correct.done.title"),
              body: t("approval.correct.done.body"),
            }
          : {
              title: t("approval.approve.done.title"),
              body: t("approval.approve.done.body"),
            };
        const offKey = isAboutMe
          ? "approval.off.aboutYou"
          : off === "changed" && about === "change_setting"
            ? "approval.off.changedSetting"
            : off && off !== "answered"
              ? (`approval.off.${off}` as const)
              : null;
        const end = correction?.to.kind;
        const goesOn = correction?.from.kind === "RECIPIENT";
        const finalWords = [
          ...(end === "RECIPIENT" || end === "SELLER" ? [t(`approval.correct.final.${end}`)] : []),
          ...(goesOn ? [t("approval.correct.goesOn")] : []),
        ];
        const isAboutParcel =
          evidence.kind === "parcel" ||
          evidence.kind === "problem" ||
          evidence.kind === "correction";
        const isDoneAtOnce =
          about !== "extra_code" && about !== "take_custody" && about !== "accept_hand_over";
        return (
          <>
            <DecisionNews decision={approve} done={doneWords} />
            <DecisionNews decision={correct} done={doneWords} />
            <DecisionNews
              decision={decline}
              done={{
                title: t("approval.decline.done.title"),
                body: t("approval.decline.done.body"),
              }}
            />
            {isOpen && hasMovedSince(request, evidence) ? (
              <Notice
                tone="attention"
                Icon={WarningOutlined}
                title={t("approval.moved.title")}
                body={t("approval.moved.body")}
              />
            ) : null}
            <Section title={t("approval.evidence")}>
              {evidence.kind === "parcel" ? (
                <ParcelEvidence story={evidence.story} readContact={port.contact} />
              ) : null}
              {evidence.kind === "problem" ? (
                <ProblemEvidence {...evidence} readContact={port.contact} />
              ) : null}
              {evidence.kind === "correction" ? (
                <>
                  <CorrectionEvidence
                    correction={evidence.correction}
                    reason={request.reason}
                    isOpen={isOpen}
                    isBeforeLast={
                      evidence.story !== null &&
                      evidence.correction.happenedAt <
                        (lastCertain(evidence.story.parcel)?.occurredAt ?? 0)
                    }
                  />
                  {evidence.story ? (
                    <ParcelEvidence story={evidence.story} readContact={port.contact} />
                  ) : null}
                  {evidence.wait ? (
                    <ManyParcels wait={evidence.wait} onRetry={record.reload} />
                  ) : null}
                </>
              ) : null}
              {evidence.kind === "place" ? (
                <PlaceEvidence place={evidence.place} missing={request.missing} />
              ) : null}
              {evidence.kind === "role" ? (
                <RoleEvidence role={evidence.role} isOpen={isOpen} />
              ) : null}
              {evidence.kind === "setting" ? <SettingEvidence setting={evidence.setting} /> : null}
              {evidence.kind === "otherParcel" ||
              evidence.kind === "notNamed" ||
              evidence.kind === "notShown" ||
              evidence.kind === "unread" ? (
                <OffWhy>{t(`approval.off.${evidence.kind}`)}</OffWhy>
              ) : null}
              {evidence.kind === "manyParcels" ? (
                <ManyParcels wait={evidence} onRetry={record.reload} />
              ) : null}
            </Section>
            <Section title={t("approval.why")}>
              <DetailList
                items={[
                  {
                    label: t("approval.who"),
                    value: whoWords(
                      { id: request.askedBy, name: request.askedByName },
                      isMe,
                      messages,
                    ),
                  },
                  { label: t("approval.asked"), value: when(askedAt) },
                  { label: t("approval.reason"), value: request.reason },
                  ...(off === "unagreed"
                    ? []
                    : [
                        {
                          label: t(isDoneAtOnce ? "setting.waiting.ends" : "approval.ends"),
                          value: endsAt === null ? t("approvals.noEnd") : when(endsAt),
                        },
                      ]),
                ]}
              />
            </Section>
            {request.answeredBy !== null ? (
              <Section title={t("approval.answered")}>
                <DetailList
                  items={[
                    {
                      label: t("approval.answered.who"),
                      value: whoWords(
                        { id: request.answeredBy, name: request.answeredByName },
                        isMe,
                        messages,
                      ),
                    },
                    {
                      label: t("approval.answered.when"),
                      value:
                        request.answeredAt === null
                          ? t("staff.notKnown")
                          : when(request.answeredAt),
                    },
                    ...(isDoneAtOnce || status === "declined"
                      ? []
                      : [
                          {
                            label: t("approval.answered.used"),
                            value:
                              request.usedAt === null
                                ? t("approval.answered.notUsed")
                                : when(request.usedAt),
                          },
                        ]),
                  ]}
                />
                {about === "extra_code" &&
                status === "approved" &&
                evidence.kind === "parcel" &&
                (isMine || isMe(request.answeredBy)) ? (
                  <>
                    <p>{t("approval.use.body")}</p>
                    <ButtonLink
                      type="primary"
                      href={`${parcelHref(evidence.story.parcel.id)}?approval=${encodeURIComponent(id)}`}
                    >
                      {t("approval.use")}
                    </ButtonLink>
                  </>
                ) : null}
                {correction && !correction.isMade && status === "approved" && off !== "over" ? (
                  <>
                    <p>{t("approval.correct.left")}</p>
                    {resolves ? (
                      <Button type="primary" disabled={!online} onClick={correct.open}>
                        {t("approval.correct.apply")}
                      </Button>
                    ) : null}
                  </>
                ) : null}
                {about === "accept_hand_over" && status === "approved" && off !== "over" ? (
                  <>
                    <p>{t("approval.use.problem.body")}</p>
                    <ButtonLink type="primary" href={problemHref(request.subjectId)}>
                      {t("approval.use.problem")}
                    </ButtonLink>
                  </>
                ) : null}
              </Section>
            ) : null}
            {status === "open" || off === "over" || off === "unagreed" ? (
              <Section title={t("approval.answer")}>
                {offKey ? <OffWhy>{t(offKey)}</OffWhy> : <p>{t("approval.may")}</p>}
                {isAboutParcel && isOpen && off === null ? <OwnParcelNote /> : null}
                {isOpen ? (
                  <div className={styles.pair}>
                    {off === null && !isAboutMe ? (
                      <Button
                        icon={<CheckOutlined aria-hidden />}
                        disabled={!online}
                        onClick={approve.open}
                      >
                        {t("approval.approve")}
                      </Button>
                    ) : null}
                    <Button
                      icon={<CloseOutlined aria-hidden />}
                      disabled={!online}
                      onClick={decline.open}
                    >
                      {t(isMine ? "approval.takeBack" : "approval.decline")}
                    </Button>
                  </div>
                ) : null}
              </Section>
            ) : null}
            <DecisionDialog
              decision={approve}
              title={t(`approval.approve.title.${about}`)}
              consequence={{
                changes: [
                  evidence.kind === "setting"
                    ? settingChange(evidence.setting, now, messages)
                    : evidence.kind === "role"
                      ? t(evidence.role.isNew ? "approval.role.invited" : "approval.role.at_once")
                      : t(`approval.approve.change.${about}`, { to: taker }),
                  ...finalWords,
                  ...(isDoneAtOnce || endsAt === null
                    ? []
                    : [t("approval.approve.once", { when: when(endsAt) })]),
                ],
                stays: [t(`approval.approve.stay.${about}`)],
                told: [
                  t(
                    correction
                      ? "approval.correct.told"
                      : evidence.kind === "role" && canAgree(request.role)
                        ? "approval.role.told"
                        : "approval.told",
                  ),
                ],
              }}
              safe={t("approval.back")}
              confirm={t("approval.approve")}
              onConfirm={() => approve.send(answer)}
            />
            <DecisionDialog
              decision={correct}
              title={t("approval.approve.title.correct_holder")}
              consequence={{
                changes: [
                  t("approval.approve.change.correct_holder", { to: taker }),
                  ...finalWords,
                ],
                stays: [t("approval.approve.stay.correct_holder")],
                told: [t("approval.correct.told")],
              }}
              safe={t("approval.back")}
              confirm={t("approval.correct.apply")}
              onConfirm={() => {
                if (step) correct.send(step);
              }}
            />
            <DecisionDialog
              decision={decline}
              title={t(isMine ? "approval.takeBack.title" : "approval.decline.title")}
              consequence={{
                changes: [t(isMine ? "approval.takeBack.change" : "approval.decline.change")],
                stays: [t("approval.decline.stay")],
                told: isMine ? [t("staff.happen.nobody")] : [t("approval.told")],
              }}
              safe={t("approval.back")}
              confirm={t(isMine ? "approval.takeBack" : "approval.decline")}
              onConfirm={() => decline.send(answer)}
            />
          </>
        );
      }}
    </RecordPage>
  );
}
