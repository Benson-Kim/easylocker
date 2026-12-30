"use client";

import { WarningOutlined } from "@ant-design/icons";

import { ButtonLink } from "../../components/ButtonLink";
import { DetailList } from "../../components/DetailList";
import { Notice } from "../../components/Notice";
import { Section } from "../../components/Section";
import { OffWhy } from "../../components/staff/OffWhy";
import { OldAndNew } from "../../components/staff/OldAndNew";
import { useStaff } from "../../components/staff/StaffContext";
import { momentWords } from "../../components/staff/words";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import "../../lib/i18n/holders";
import "../../lib/i18n/objection";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { approvalHref, correctHref, personHref } from "../../lib/navigation/staffPaths";
import { hasEnded } from "../../lib/status/parcelStates";
import { sideWords } from "../holders/model";
import type { ProblemDetails, WhatWeWrote } from "./port";

function WhatStands({ wrote }: { wrote: WhatWeWrote }) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const { isMe } = useStaff();
  const { from, to, names, happenedAt, evidence, people, approvalId } = wrote;
  const who = people
    .map(({ id, name }) => (isMe(id) ? t("staff.you") : (name ?? t("staff.colleague"))))
    .join(", ");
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

/** What our own staff wrote down, for a person who had no part in it. */
export function Objection({ problem }: { problem: ProblemDetails }) {
  const { t } = useLanguage();
  const { may } = useStaff();
  const { objection, wrote, parcelId, parcel, settled } = problem;
  const isOver = objection === "holder" && parcel !== null && hasEnded(parcel.status);
  if (!objection) return null;
  return (
    <>
      <Section title={t(`problem.objection.${objection}.wrote`)}>
        {objection === "seller" ? (
          <WhoSentItBack problem={problem} />
        ) : wrote ? (
          <WhatStands wrote={wrote} />
        ) : (
          <OffWhy>{t("problem.objection.unread")}</OffWhy>
        )}
      </Section>
      {settled ? null : (
        <Notice
          tone="attention"
          Icon={WarningOutlined}
          title={t("problem.objection.do")}
          body={t(isOver ? "problem.objection.holder.ended" : `problem.objection.${objection}.do`)}
          action={
            objection === "holder" && !isOver && parcelId && may("custody_exceptions.resolve") ? (
              <ButtonLink href={correctHref(parcelId)}>{t("holder.open")}</ButtonLink>
            ) : undefined
          }
        />
      )}
    </>
  );
}
