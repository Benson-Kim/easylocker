"use client";

import { FileProtectOutlined } from "@ant-design/icons";
import { Button, Checkbox } from "antd";
import { useCallback, useState } from "react";

import { DetailList } from "../../components/DetailList";
import { Notice } from "../../components/Notice";
import { Section } from "../../components/Section";
import { BigValue } from "../../components/staff/BigValue";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { HiddenPhone } from "../../components/staff/HiddenPhone";
import { NoteField } from "../../components/staff/NoteField";
import { OffWhy } from "../../components/staff/OffWhy";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { isRefusedAs } from "../../components/staff/trouble";
import { useDecision } from "../../components/staff/useDecision";
import { useNote } from "../../components/staff/useNote";
import { useRecord } from "../../components/staff/useRecord";
import { ProblemText } from "../../components/ProblemText";
import { momentWords } from "../../components/staff/words";
import { StatusTag } from "../../components/StatusTag";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { formatMoney } from "../../lib/format/values";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { Decision, Paper, SellerDetails, SellersPort, SellerStatus } from "./port";
import { SellerTag } from "./SellerTag";

export interface SellerPageProps {
  port: SellersPort;
  sellerId: string;
}

const offered: Record<SellerStatus, readonly Decision[]> = {
  pending: ["approve", "reject"],
  active: ["suspend"],
  suspended: ["reinstate"],
  closed: [],
};
const needs = {
  approve: "organisations.review",
  reject: "organisations.review",
  suspend: "organisations.suspend",
  reinstate: "organisations.suspend",
} as const;
/** Whoever registered a seller may still turn them away. */
const LETS_IN: ReadonlySet<Decision> = new Set(["approve", "reinstate"]);
const paperTags = { pending: "WAITING", accepted: "ACCEPTED", rejected: "REJECTED" } as const;
const paperKinds = ["kyc", "licence", "insurance", "permit", "contract", "evidence"] as const;
const kindOf = (kind: string) => paperKinds.find((one) => one === kind) ?? "unknown";

type PaperAnswer = Parameters<SellersPort["answerPaper"]>[0];

function Papers({
  port,
  seller,
  record,
}: {
  port: SellersPort;
  seller: SellerDetails;
  record: RecordOf;
}) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const { online, isMe } = useStaff();
  const [asked, setAsked] = useState<{ paper: Paper; isGood: boolean } | null>(null);
  const [isSeen, setIsSeen] = useState(false);
  const [isMissing, setIsMissing] = useState(false);
  const print = seller.papers.reduce((sum, { version }) => sum + 1_000 + version, 0);
  const answer = useDecision<PaperAnswer, unknown>({
    step: `seller:${seller.id}:paper`,
    write: port.answerPaper,
    record,
    version: print,
  });
  const ask = (paper: Paper, isGood: boolean) => {
    setAsked({ paper, isGood });
    setIsSeen(false);
    setIsMissing(false);
    answer.open();
  };
  return (
    <Section title={t("seller.papers")}>
      <DecisionNews
        decision={answer}
        done={{ title: t("seller.paper.done.title"), body: t("seller.paper.done.body") }}
      />
      {seller.papers.length === 0 ? <p>{t("seller.papers.none")}</p> : null}
      <ul className={styles.cards}>
        {seller.papers.map((paper) => (
          <li key={paper.id} className={styles.card}>
            <span className={styles.line}>
              <span className={styles.strong}>{t(`seller.paper.${kindOf(paper.kind)}`)}</span>
              <StatusTag domain="document" code={paperTags[paper.answer]} />
            </span>
            <span>
              {t(paper.isPicture ? "seller.paper.picture" : "seller.paper.file", {
                size: paper.sizeKb,
                when: momentWords(paper.sentAt, format, messages),
              })}
            </span>
            {paper.endsOn ? (
              <span>
                {t("seller.paper.ends", {
                  date: format.date(Date.parse(`${paper.endsOn}T12:00:00Z`)),
                })}
              </span>
            ) : null}
            {paper.answeredBy ? (
              <span className={styles.quiet}>
                {t("seller.paper.by", {
                  who: t(isMe(paper.answeredBy) ? "staff.you" : "staff.colleague"),
                })}
              </span>
            ) : null}
            {paper.answer === "pending" && seller.status !== "closed" ? (
              <span className={styles.line}>
                {([true, false] as const).map((isGood) => (
                  <Button
                    key={String(isGood)}
                    disabled={!online}
                    aria-label={`${t(isGood ? "seller.paper.accept" : "seller.paper.reject")}: ${t(`seller.paper.${kindOf(paper.kind)}`)}`}
                    onClick={() => ask(paper, isGood)}
                  >
                    {t(isGood ? "seller.paper.accept" : "seller.paper.reject")}
                  </Button>
                ))}
              </span>
            ) : null}
          </li>
        ))}
      </ul>
      <OffWhy>{t("seller.papers.closed")}</OffWhy>
      <DecisionDialog
        decision={answer}
        title={t(asked?.isGood ? "seller.paper.accept.title" : "seller.paper.reject.title")}
        consequence={{
          changes: [t(asked?.isGood ? "seller.paper.accept.change" : "seller.paper.reject.change")],
          stays: [t("seller.paper.stay")],
          told: [t(asked?.isGood ? "staff.happen.nobody" : "seller.paper.reject.told")],
        }}
        safe={t("seller.paper.safe")}
        confirm={t(asked?.isGood ? "seller.paper.accept" : "seller.paper.reject")}
        onConfirm={() => {
          setIsMissing(!isSeen);
          if (!asked || !isSeen) return;
          const { paper, isGood } = asked;
          answer.send({ sellerId: seller.id, paperId: paper.id, version: paper.version, isGood });
        }}
      >
        <div>
          <Checkbox
            className={styles.option ?? ""}
            checked={isSeen}
            onChange={(event) => {
              setIsSeen(event.target.checked);
              setIsMissing(false);
            }}
          >
            <span className={styles.strong}>{t("seller.paper.seen")}</span>
            <br />
            {t("seller.paper.seen.help")}
          </Checkbox>
          {isMissing ? <ProblemText>{t("seller.paper.seen.missing")}</ProblemText> : null}
        </div>
      </DecisionDialog>
    </Section>
  );
}

type RecordOf = ReturnType<typeof useRecord<SellerDetails>>;
type Decided = Parameters<SellersPort["decide"]>[0];

function MayDo({ seller }: { seller: SellerDetails }) {
  const { t } = useLanguage();
  const { limits, status } = seller;
  const inWords = limits
    ? t("seller.limits.value", {
        parcels: limits.parcelsPerDay,
        value: formatMoney(limits.mostValue),
      })
    : t("staff.notKnown");
  return (
    <Section title={t("seller.may")}>
      <div className={styles.oldNew}>
        <div className={styles.value}>
          <span className={styles.quiet}>{t("seller.may.now")}</span>
          <BigValue>{t(status === "active" ? "seller.may.book" : "seller.may.nothing")}</BigValue>
          {status === "active" ? <span>{inWords}</span> : null}
        </div>
        {status === "pending" || status === "suspended" ? (
          <div className={`${styles.value} ${styles.valueNew}`}>
            <span className={styles.quiet}>{t(`seller.may.after.${status}`)}</span>
            <BigValue>{t("seller.may.book")}</BigValue>
            <span>{inWords}</span>
          </div>
        ) : null}
      </div>
    </Section>
  );
}

export function SellerPage({ port, sellerId }: SellerPageProps) {
  const messages = useLanguage();
  const { t } = messages;
  const { online, onLoaded, may, isMe } = useStaff();
  const format = useTimeFormat();
  const load = useCallback((signal: AbortSignal) => port.load(sellerId, signal), [port, sellerId]);
  const record = useRecord<SellerDetails>({ load, online, onLoaded });
  const [decision, setDecision] = useState<Decision>("approve");
  const deciding = useDecision<Decided, unknown>({
    step: `seller:${sellerId}:decide`,
    write: port.decide,
    record,
  });
  const note = useNote(`seller:${sellerId}:note`);
  return (
    <RecordPage
      record={record}
      name={t("seller.name")}
      back={{ href: "/sellers", label: t("nav.sellers") }}
      head={(seller) => ({
        title: seller.name,
        tag: <SellerTag status={seller.status} />,
        detail: (
          <p className={styles.quiet}>
            {t("seller.registered", { when: momentWords(seller.registeredAt, format, messages) })}
          </p>
        ),
      })}
    >
      {(seller) => {
        const { id, version, status, papers, decisions } = seller;
        const isOwn = (["own_organisation", "registered_by_you"] as const).find((code) =>
          isRefusedAs(deciding.problem, code),
        );
        const choices = offered[status].filter(
          (one) => may(needs[one]) && isOwn !== "own_organisation" && !(isOwn && LETS_IN.has(one)),
        );
        return (
          <>
            <DecisionNews
              decision={deciding}
              done={{
                title: t(`seller.${decision}.done.title`),
                body: t(`seller.${decision}.done.body`),
              }}
            />
            <div className={styles.columns}>
              <div className={styles.main}>
                <Section title={t("seller.facts")}>
                  <DetailList
                    items={[
                      {
                        label: t("sellers.column.who"),
                        value: t(seller.isBusiness ? "sellers.business" : "sellers.individual"),
                      },
                      { label: t("sellers.column.short"), value: seller.shortName },
                      {
                        label: t("story.recipient.phone"),
                        value: <HiddenPhone phone={seller.phone} />,
                      },
                      { label: t("seller.email"), value: seller.email ?? t("staff.none") },
                      { label: t("seller.address"), value: seller.address ?? t("staff.none") },
                      {
                        label: t("seller.tax"),
                        value: seller.taxNumber
                          ? `${seller.taxNumber}. ${t(seller.isTaxNumberChecked ? "seller.tax.checked" : "seller.tax.claimed")}`
                          : t("staff.none"),
                      },
                    ]}
                  />
                </Section>
                <Papers port={port} seller={seller} record={record} />
              </div>
              <div className={styles.aside}>
                <MayDo seller={seller} />
                {isOwn ? <OffWhy>{t(`staff.refused.${isOwn}.body`)}</OffWhy> : null}
                {choices.length > 0 ? (
                  <Section title={t("seller.decide")}>
                    {status === "pending" && papers.length === 0 ? (
                      <Notice
                        tone="attention"
                        Icon={FileProtectOutlined}
                        title={t("seller.noPapers.title")}
                        body={t("seller.noPapers.body")}
                      />
                    ) : null}
                    {status === "pending" ? <OffWhy>{t("seller.know")}</OffWhy> : null}
                    <NoteField
                      label={t("seller.reason")}
                      value={note.value}
                      problem={note.problem}
                      longest={500}
                      onChange={note.onChange}
                    />
                    <div className={styles.actions}>
                      {choices.map((one) => (
                        <Button
                          key={one}
                          disabled={!online}
                          onClick={() => {
                            setDecision(one);
                            if (note.checked() !== null) deciding.open();
                          }}
                        >
                          {t(`seller.${one}`)}
                        </Button>
                      ))}
                    </div>
                  </Section>
                ) : null}
              </div>
            </div>
            <Section title={t("seller.history")}>
              {decisions.length === 0 ? <p>{t("seller.history.none")}</p> : null}
              <ol className={styles.cards}>
                {decisions.map((one) => (
                  <li key={`${one.at} ${one.decision}`} className={styles.card}>
                    <span className={styles.strong}>{t(`seller.was.${one.decision}`)}</span>
                    <span>{one.reason}</span>
                    <span className={styles.quiet}>
                      {`${t(isMe(one.by) ? "staff.you" : "staff.colleague")}, ${momentWords(one.at, format, messages)}`}
                    </span>
                  </li>
                ))}
              </ol>
            </Section>
            <DecisionDialog
              decision={deciding}
              title={t(`seller.${decision}.title`, { name: seller.name })}
              consequence={{
                changes: [t(`seller.${decision}.change`)],
                stays: [t(`seller.${decision}.stay`)],
                told: [t("staff.happen.nobody")],
              }}
              safe={t("problem.decide.safe")}
              confirm={t(`seller.${decision}`)}
              isDangerous={decision === "reject" || decision === "suspend"}
              onConfirm={() => {
                const reason = note.checked();
                if (reason !== null) deciding.send({ sellerId: id, version, decision, reason });
              }}
            />
          </>
        );
      }}
    </RecordPage>
  );
}
