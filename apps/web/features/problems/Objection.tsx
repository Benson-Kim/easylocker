"use client";

import { WarningOutlined } from "@ant-design/icons";

import { ButtonLink } from "../../components/ButtonLink";
import { DetailList } from "../../components/DetailList";
import { Notice } from "../../components/Notice";
import { Section } from "../../components/Section";
import { OffWhy } from "../../components/staff/OffWhy";
import { OldAndNew } from "../../components/staff/OldAndNew";
import { Options } from "../../components/staff/Options";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { momentWords } from "../../components/staff/words";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import "../../lib/i18n/holders";
import "../../lib/i18n/objection";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { approvalHref, correctHref, personHref } from "../../lib/navigation/staffPaths";
import { hasEnded } from "../../lib/status/parcelStates";
import { sideWords } from "../holders/model";
import { answersTo, needsTheRecord } from "./model";
import type { Answer, OurWord, ProblemDetails, WhatWeWrote } from "./port";

function WhatStands({ wrote }: { wrote: WhatWeWrote }) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const { isMe } = useStaff();
  const { from, to, names, happenedAt, evidence, people, approvalId } = wrote;
  const who = whoWrote(people, isMe, t);
  return (
    <>
      <OldAndNew
        old={{ label: t("problem.objection.before"), value: sideWords(from, names, messages) }}
        next={{ label: t("problem.objection.since"), value: sideWords(to, names, messages) }}
      />
      <DetailList
        items={[
          { label: t("problem.objection.at"), value: momentWords(happenedAt, format, messages) },
          { label: t("problem.objection.evidence"), value: evidence },
          { label: t("problem.objection.who"), value: who },
        ]}
      />
      {approvalId ? (
        <ButtonLink href={approvalHref(approvalId)}>{t("problem.objection.open")}</ButtonLink>
      ) : null}
    </>
  );
}

function WhoSentItBack({ problem }: { problem: ProblemDetails }) {
  const { t } = useLanguage();
  const { isMe, may } = useStaff();
  const { personId, parcel } = problem;
  const reason = parcel?.askedBack?.staffReason;
  return (
    <>
      <DetailList
        items={[
          {
            label: t("problem.objection.reason"),
            value: reason ? t(`sendBack.reason.${reason}`) : t("staff.notKnown"),
          },
          {
            label: t("problem.objection.sentBy"),
            value: t(
              personId === null
                ? "staff.notKnown"
                : isMe(personId)
                  ? "staff.you"
                  : "staff.colleague",
            ),
          },
        ]}
      />
      {personId && may("staff.approve") ? (
        <ButtonLink href={personHref(personId)}>{t("problem.objection.person")}</ButtonLink>
      ) : null}
    </>
  );
}

function whoWrote(
  people: WhatWeWrote["people"],
  isMe: (id: string) => boolean,
  t: (key: "staff.you" | "staff.colleague") => string,
) {
  return people
    .map(({ id, name }) => (isMe(id) ? t("staff.you") : (name ?? t("staff.colleague"))))
    .join(", ");
}

function OurWordNow({ word }: { word: OurWord }) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const { isMe } = useStaff();
  const { people, writtenAt, said, saidAt } = word;
  return (
    <DetailList
      items={[
        {
          label: t("problem.objection.writtenAt"),
          value: momentWords(writtenAt, format, messages),
        },
        { label: t("problem.objection.who"), value: whoWrote(people, isMe, t) },
        ...(said && saidAt !== null
          ? [
              {
                label: t("problem.objection.saidAt"),
                value: t(`problem.objection.${said}`, {
                  when: momentWords(saidAt, format, messages),
                }),
              },
            ]
          : []),
      ]}
    />
  );
}

/** What whoever objected hears. It is one of a few sentences, so no name can get into it. */
export function AnswerOptions({
  objection,
  value,
  isMissing,
  onChange,
}: {
  objection: NonNullable<ProblemDetails["objection"]>;
  value: Answer | null;
  isMissing: boolean;
  onChange: (answer: Answer) => void;
}) {
  const { t } = useLanguage();
  return (
    <>
      <Options
        legend={t("problem.answer")}
        value={value}
        options={answersTo[objection].map((one) => ({
          value: one,
          label: t(`problem.answer.${one}`),
          ...(needsTheRecord(one) ? { help: t("problem.answer.record") } : {}),
          ...(one === "not_found" ? { help: t("problem.answer.nobodyPays") } : {}),
        }))}
        problem={isMissing ? t("problem.answer.missing") : null}
        onChange={onChange}
      />
      <p className={styles.quiet}>{t("problem.answer.hint")}</p>
    </>
  );
}

export function AnswerGiven({ answer }: { answer: Answer }) {
  const { t } = useLanguage();
  return (
    <DetailList
      items={[{ label: t("problem.answer.was"), value: t(`problem.answer.${answer}`) }]}
    />
  );
}

/** What our own staff wrote down, for a person who had no part in it. */
export function Objection({ problem }: { problem: ProblemDetails }) {
  const { t } = useLanguage();
  const { may } = useStaff();
  const { objection, wrote, ourWord, parcelId, parcel, settled } = problem;
  const isUndone = ourWord?.isUndone ?? false;
  const isOver = objection === "holder" && parcel !== null && hasEnded(parcel.status);
  const canCorrect =
    may("custody_exceptions.resolve") &&
    ((objection === "holder" && !isOver) || (objection === "recipient" && !isUndone));
  if (!objection) return null;
  return (
    <>
      <Section title={t(`problem.objection.${objection}.wrote`)}>
        {ourWord ? <OurWordNow word={ourWord} /> : null}
        {objection === "seller" ? (
          <WhoSentItBack problem={problem} />
        ) : wrote ? (
          <WhatStands wrote={wrote} />
        ) : ourWord ? (
          <p>{t("problem.objection.accepted")}</p>
        ) : (
          <OffWhy>{t("problem.objection.unread")}</OffWhy>
        )}
      </Section>
      {settled ? null : (
        <Notice
          tone="attention"
          Icon={WarningOutlined}
          title={t("problem.objection.do")}
          body={t(
            isOver
              ? "problem.objection.holder.ended"
              : isUndone
                ? "problem.objection.recipient.undone"
                : `problem.objection.${objection}.do`,
          )}
          action={
            canCorrect && parcelId ? (
              <ButtonLink href={correctHref(parcelId)}>
                {t(
                  objection === "recipient"
                    ? "problem.objection.recipient.stillThere"
                    : "holder.open",
                )}
              </ButtonLink>
            ) : undefined
          }
        />
      )}
    </>
  );
}
