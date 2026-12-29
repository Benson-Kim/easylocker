"use client";

import { WarningOutlined } from "@ant-design/icons";

import { DetailList } from "../../components/DetailList";
import { Notice } from "../../components/Notice";
import { OffWhy } from "../../components/staff/OffWhy";
import { OldAndNew } from "../../components/staff/OldAndNew";
import { momentWords } from "../../components/staff/words";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { sideWords } from "../holders/model";
import type { CorrectionFacts } from "./port";

export interface CorrectionEvidenceProps {
  correction: CorrectionFacts;
  /** What whoever asked wrote, which stands further down. */
  reason: string;
  /** While somebody can still answer. */
  isOpen: boolean;
  /** It is from before the newest hand-over that both sides recorded. */
  isBeforeLast: boolean;
}

/** Who has the parcel by the record, who has it by a colleague's word, and what that word is. */
export function CorrectionEvidence(props: CorrectionEvidenceProps) {
  const { correction, reason, isOpen, isBeforeLast } = props;
  const messages = useLanguage();
  const { t, plural } = messages;
  const format = useTimeFormat();
  const { from, to, names, happenedAt, evidence, hasAskedBuyer, askedLately } = correction;
  const { takerHasNoPhone } = correction;
  const giver = sideWords(from, names, messages);
  return (
    <>
      <OldAndNew
        old={{ label: t(isOpen ? "holder.now" : "approval.correct.before"), value: giver }}
        next={{ label: t("holder.after"), value: sideWords(to, names, messages) }}
      />
      <DetailList
        items={[
          {
            label: t("approval.correct.happened"),
            value: momentWords(happenedAt, format, messages),
          },
          ...(evidence === reason
            ? []
            : [{ label: t("approval.correct.evidence"), value: evidence }]),
          ...(to.kind === "RECIPIENT"
            ? [
                {
                  label: t("approval.correct.buyer"),
                  value: t(
                    hasAskedBuyer ? "approval.correct.buyer.yes" : "approval.correct.buyer.no",
                  ),
                },
              ]
            : []),
        ]}
      />
      {isOpen ? (
        <Notice
          tone="attention"
          Icon={WarningOutlined}
          title={t("approval.correct.check.title")}
          body={t("approval.correct.check.body", { from: giver })}
        />
      ) : null}
      {isOpen && isBeforeLast ? (
        <Notice
          tone="attention"
          Icon={WarningOutlined}
          title={t("approval.correct.last.title")}
          body={t("approval.correct.last.body")}
        />
      ) : null}
      {isOpen && takerHasNoPhone && to.kind === "RIDER" ? (
        <Notice
          tone="neutral"
          Icon={WarningOutlined}
          title={t("approval.correct.noPhone.title")}
          body={t("approval.correct.noPhone.body")}
        />
      ) : null}
      {isOpen && askedLately !== null && askedLately > 1 ? (
        <OffWhy>{plural("approval.correct.lately", askedLately)}</OffWhy>
      ) : null}
    </>
  );
}
