"use client";

import {
  FileSearchOutlined,
  InfoCircleOutlined,
  PauseCircleOutlined,
  RiseOutlined,
  TeamOutlined,
} from "@ant-design/icons";
import { Button } from "antd";
import dynamic from "next/dynamic";
import { useCallback, useState } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { DetailList } from "../../components/DetailList";
import { Notice } from "../../components/Notice";
import { Section } from "../../components/Section";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { NoteField } from "../../components/staff/NoteField";
import { OffWhy } from "../../components/staff/OffWhy";
import { Options } from "../../components/staff/Options";
import { OwnParcelNote } from "../../components/staff/OwnParcelNote";
import { RecordPage } from "../../components/staff/RecordPage";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { isRefusedAs } from "../../components/staff/trouble";
import { useDecision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useNote } from "../../components/staff/useNote";
import { useRecord } from "../../components/staff/useRecord";
import { Versus } from "../../components/staff/Versus";
import { ageWords, agoWords, momentWords, shortId } from "../../components/staff/words";
import { StatusTag } from "../../components/StatusTag";
import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { formatTrackingNumber } from "../../lib/format/values";
import { useWaitWords } from "../../components/useWaitWords";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { approvalHref, deviceHref, numberHref } from "../../lib/navigation/staffPaths";
import "../../lib/i18n/calls";
import { DeviceTag } from "../devices/DeviceTag";
import { TheirParcels, WhomToCall } from "./CallThem";
import {
  comparedSides,
  gapView,
  hadAPart,
  holderName,
  isAboutMovement,
  isAboutNumber,
  isGap,
  needsTwoPeople,
  problemTitle,
  recordFacts,
  waysToEnd,
} from "./model";
import type { Answer, ProblemDetails, ProblemsPort, Ruling, Step } from "./port";

/** Kept out of the first download, because few problems are about what our staff wrote. */
const Objection = dynamic(() => import("./Objection").then((one) => one.Objection));
const AnswerOptions = dynamic(() => import("./Objection").then((one) => one.AnswerOptions));
const AnswerGiven = dynamic(() => import("./Objection").then((one) => one.AnswerGiven));
/** Loaded with the first problem that somebody can hand on or that has a note. */
const HandOn = dynamic(() => import("./HandOn").then((one) => one.HandOn));
const Notes = dynamic(() => import("./HandOn").then((one) => one.Notes));

export interface ProblemPageProps {
  port: ProblemsPort;
  problemId: string;
}

interface PartProps {
  problem: ProblemDetails;
}

function Evidence({ problem }: PartProps) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const compared = comparedSides(problem, messages, format);
  const { records, placeNames } = problem;
  const hasUnnamed = records.some(({ movement }) =>
    [movement?.from, movement?.to].some(
      (holder) => holder?.kind === "LOCATION" && !placeNames[holder.id],
    ),
  );
  return (
    <>
      {compared ? (
        <Section title={t("problem.compare")}>
          <Versus label={t("problem.compare")} {...compared} />
          <p className={styles.quiet}>{t("problem.compare.noAnswer")}</p>
          {hasUnnamed ? <OffWhy>{t("problem.compare.names")}</OffWhy> : null}
        </Section>
      ) : null}
      {records.length === 0 && !isGap(problem) ? (
        <Section title={t("problem.record")}>
          <p>{t("problem.record.none")}</p>
        </Section>
      ) : null}
      {records.map((record, index) => (
        <Section
          key={record.id}
          title={
            records.length === 1
              ? t("problem.record")
              : t("problem.record.numbered", { number: index + 1 })
          }
        >
          <DetailList items={recordFacts(record, messages, format, problem.placeNames)} />
          <details>
            <summary className={styles.summary}>{t("problem.record.said")}</summary>
            {record.said === null ? (
              <p>{t("problem.record.saidNothing")}</p>
            ) : (
              <pre className={styles.raw} tabIndex={0}>
                {record.said}
              </pre>
            )}
          </details>
        </Section>
      ))}
    </>
  );
}

function About({ problem }: PartProps) {
  const messages = useLanguage();
  const { t } = messages;
  const { may } = useStaff();
  const now = useNow();
  const { parcel, parcelId, device, deviceId } = problem;
  const { when } = useWaitWords(problem.wait);
  return (
    <>
      {problem.personId && !parcelId ? null : (
        <Section title={t("problem.parcel")}>
          {parcel ? (
            <>
              <p className={styles.line}>
                <span className={styles.strong}>{formatTrackingNumber(parcel.trackingNumber)}</span>
                <StatusTag domain="parcel" code={parcel.status} />
              </p>
              <ButtonLink href={`/parcels/${encodeURIComponent(parcel.id)}`}>
                {t("problems.openParcel")}
              </ButtonLink>
            </>
          ) : (
            <p>
              {t(
                problem.wait
                  ? "problem.parcel.wait"
                  : parcelId
                    ? "problem.parcel.hidden"
                    : "problem.parcel.none",
              )}{" "}
              {problem.wait ? when : null}
            </p>
          )}
        </Section>
      )}
      {deviceId ? (
        <Section title={t("problem.device")}>
          <DetailList
            items={[
              { label: t("problem.fact.device"), value: shortId(deviceId) },
              ...(device
                ? [
                    {
                      label: t("problem.device.status"),
                      value: <DeviceTag status={device.status} />,
                    },
                    {
                      label: t("problem.device.heard"),
                      value:
                        device.lastHeardAt === null
                          ? t("staff.never")
                          : agoWords(device.lastHeardAt, now, messages),
                    },
                  ]
                : []),
            ]}
          />
          {may("devices.read") ? (
            <ButtonLink href={deviceHref(deviceId)}>{t("problem.device.open")}</ButtonLink>
          ) : null}
        </Section>
      ) : null}
    </>
  );
}

function Settled({ problem }: PartProps) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const { isMe } = useStaff();
  const { settled } = problem;
  if (!settled) return null;
  return (
    <Section title={t("problem.settled.title")}>
      <DetailList
        items={[
          {
            label: t("problem.settled.what"),
            value: settled.ruling
              ? t(`problem.settled.${settled.ruling === "settled" ? "itself" : settled.ruling}`)
              : t("staff.notKnown"),
          },
          { label: t("problem.settled.why"), value: settled.reason ?? t("staff.notKnown") },
          {
            label: t("problem.settled.by"),
            value:
              settled.by === null
                ? t("staff.notKnown")
                : isMe(settled.by)
                  ? t("staff.you")
                  : (settled.byName ?? t("staff.colleague")),
          },
          {
            label: t("problem.settled.when"),
            value:
              settled.at === null ? t("staff.notKnown") : momentWords(settled.at, format, messages),
          },
        ]}
      />
      {problem.answer ? <AnswerGiven answer={problem.answer} /> : null}
    </Section>
  );
}

type RecordOf = ReturnType<typeof useRecord<ProblemDetails>>;

function useSteps(port: ProblemsPort, record: RecordOf, here: string) {
  const second = record.state.kind === "ready" ? record.state.value.second : null;
  return {
    take: useDecision<Step, unknown>({ step: `${here}:take`, write: port.take, record }),
    passUp: useDecision<Step, unknown>({ step: `${here}:passUp`, write: port.passUp, record }),
    give: useDecision<Parameters<ProblemsPort["handOver"]>[0], unknown>({
      step: `${here}:give`,
      write: port.handOver,
      record,
    }),
    putDown: useDecision<Parameters<ProblemsPort["putDown"]>[0], unknown>({
      step: `${here}:putDown`,
      write: port.putDown,
      record,
    }),
    settle: useDecision<Parameters<ProblemsPort["settle"]>[0], unknown>({
      step: `${here}:settle`,
      write: port.settle,
      record,
    }),
    askSecond: useDecision<Parameters<ProblemsPort["askSecond"]>[0], unknown>({
      step: `${here}:askSecond`,
      write: port.askSecond,
      record,
      version: second ? 1 : 0,
    }),
    closeGap: useDecision<
      { deviceId: string; first: number; last: number; reason: string },
      unknown
    >({ step: `${here}:closeGap`, write: port.closeGap, record }),
  };
}
type Steps = ReturnType<typeof useSteps>;

const nobodyTold = "staff.happen.nobody";

/** What a decision does, in the words of its dialog. */
function useQuestion(problem: ProblemDetails, ruling: Ruling | null, isAsking: boolean) {
  const messages = useLanguage();
  const { t } = messages;
  const to = problem.records.at(0)?.movement?.to;
  const kept = t("problem.decide.kept");
  const nobody = [t(nobodyTold)];
  if (isAsking) {
    return {
      title: t("problem.second.title"),
      confirm: t("story.ask.confirm"),
      consequence: {
        changes: [t("story.takeIn.change")],
        stays: [t("problem.stays.body")],
        told: [t("story.ask.told")],
      },
    };
  }
  switch (ruling) {
    case "accepted":
      return {
        title: t("problem.accept.title"),
        confirm: t("problem.accept.confirm"),
        consequence: {
          changes: [
            to
              ? t("problem.accept.change", { to: holderName(to, problem.placeNames, messages) })
              : t("problem.accept.changeUnnamed"),
            t("problem.accept.final"),
          ],
          stays: [kept],
          told: [t("problem.accept.told")],
        },
      };
    case "rejected":
      return {
        title: t("problem.reject.title"),
        confirm: t("problem.reject.confirm"),
        consequence: {
          changes: [t("problem.reject.change")],
          stays: [t("problem.reject.stay"), kept],
          told: nobody,
        },
      };
    case "resumed":
    case "sent_back":
      return {
        title: t(`problem.${ruling}.title`),
        confirm: t(`problem.${ruling}.confirm`),
        consequence: {
          changes: [t(`problem.${ruling}.change`)],
          stays: [kept],
          told: [t("problem.accept.told")],
        },
      };
    default:
      return {
        title: t("problem.note.title"),
        confirm: t("problem.note.confirm"),
        consequence: {
          changes: [t("problem.note.change")],
          stays: [t("problem.note.stay"), kept],
          told: problem.objection ? [t("problem.answer.told")] : nobody,
        },
      };
  }
}

/** Where a hand-over without a checked code stands between the two people it takes. */
function SecondPerson({ problem }: PartProps) {
  const { t } = useLanguage();
  const { second } = problem;
  if (!second) return <OffWhy>{t("problem.second.needed")}</OffWhy>;
  return (
    <Notice
      tone={second.isApproved ? "done" : "attention"}
      Icon={TeamOutlined}
      title={t(second.isApproved ? "problem.second.agreed" : "story.asked.title")}
      body={t(second.isApproved ? "problem.second.agreed.body" : "problem.second.waits")}
      action={<ButtonLink href={approvalHref(second.id)}>{t("story.asked.open")}</ButtonLink>}
    />
  );
}

function Decide({ problem, steps }: PartProps & { steps: Steps }) {
  const { t } = useLanguage();
  const { online } = useStaff();
  const note = useNote(`problem:${problem.id}:note`);
  const [choice, setChoice] = useKept<Ruling | null>(`problem:${problem.id}:choice`, null);
  const [isMissing, setIsMissing] = useState(false);
  const [answer, setAnswer] = useKept<Answer | null>(`problem:${problem.id}:answer`, null);
  const [isAnswerMissing, setIsAnswerMissing] = useState(false);
  const { id, version, second, objection } = problem;
  const ways = waysToEnd(problem);
  const ruling = ways.length === 1 ? (ways[0] ?? null) : choice;
  const { settle, askSecond } = steps;
  const takesTwo = ruling === "accepted" && needsTwoPeople(problem);
  const isAsking = takesTwo && second === null;
  const isWaiting = takesTwo && second?.isApproved === false;
  const question = useQuestion(problem, ruling, isAsking);
  const decision = isAsking ? askSecond : settle;
  if (ways.length === 0) {
    return (
      <Section title={t("problem.decide")}>
        <OffWhy>{t("problem.unknownKind")}</OffWhy>
      </Section>
    );
  }
  return (
    <Section title={t("problem.decide")}>
      {ways.length > 1 ? (
        <>
          <Options
            legend={t("problem.decide.choose")}
            value={choice}
            options={ways.map((value) => ({
              value,
              label: t(`problem.decide.${value as "accepted"}`),
              help: t(`problem.decide.${value as "accepted"}.help`),
            }))}
            problem={isMissing ? t("problem.decide.missing") : null}
            onChange={(next) => {
              setChoice(next);
              setIsMissing(false);
            }}
          />
          {isAboutMovement(problem) ? <OffWhy>{t("problem.decide.neither")}</OffWhy> : null}
        </>
      ) : null}
      {takesTwo ? <SecondPerson problem={problem} /> : null}
      {objection ? (
        <AnswerOptions
          objection={objection}
          value={answer}
          isMissing={isAnswerMissing}
          onChange={(next) => {
            setAnswer(next);
            setIsAnswerMissing(false);
          }}
        />
      ) : null}
      {isWaiting ? null : (
        <>
          <NoteField
            label={t(ways.length > 1 ? "problem.decide.reason" : "problem.decide.note")}
            value={note.value}
            problem={note.problem}
            onChange={note.onChange}
          />
          <Button
            type="primary"
            disabled={!online}
            onClick={() => {
              const needsAnswer = objection !== null && answer === null;
              setIsMissing(ruling === null);
              setIsAnswerMissing(needsAnswer);
              if (note.checked() !== null && ruling !== null && !needsAnswer) decision.open();
            }}
          >
            {t("problem.decide.next")}
          </Button>
        </>
      )}
      <DecisionDialog
        decision={decision}
        {...question}
        safe={t("problem.decide.safe")}
        onConfirm={() => {
          const reason = note.checked();
          if (ruling === null || reason === null) return;
          if (isAsking) askSecond.send({ problemId: id, reason });
          else {
            const approvalId = takesTwo ? (second?.id ?? null) : null;
            const said = objection ? { answer } : {};
            settle.send({ id, version, ruling, reason, approvalId, ...said });
          }
        }}
      />
    </Section>
  );
}

function Gap({ problem, steps }: PartProps & { steps: Steps }) {
  const { t } = useLanguage();
  const { may, online } = useStaff();
  const note = useNote(`problem:${problem.id}:gap`);
  const gap = gapView(problem);
  const { deviceId } = problem;
  if (!gap || deviceId === null) return null;
  const { first, last, behind, hasArrived } = gap;
  const numbers = t(first === last ? "problem.gap.numbers.single" : "problem.gap.numbers.several", {
    first,
    last,
  });
  const { closeGap } = steps;
  return (
    <>
      <Section title={t("problem.gap.title")}>
        <DetailList
          items={[
            { label: t("problem.gap.missing"), value: numbers },
            { label: t("problem.gap.behind"), value: t("problem.gap.atMost", { count: behind }) },
          ]}
        />
        {hasArrived ? (
          <Notice
            tone="done"
            Icon={InfoCircleOutlined}
            title={t("problem.gap.arrived.title")}
            body={t("problem.gap.arrived.body")}
          />
        ) : (
          <Notice
            tone="neutral"
            Icon={InfoCircleOutlined}
            title={t("problem.gap.first.title")}
            body={t("problem.gap.first.body")}
          />
        )}
      </Section>
      {hasArrived ? null : (
        <Section title={t("problem.gap.last")}>
          {may("device_events.review") ? (
            <>
              <NoteField
                label={t("problem.gap.reason")}
                value={note.value}
                problem={note.problem}
                onChange={note.onChange}
              />
              <Button
                disabled={!online}
                onClick={() => {
                  if (note.checked() !== null) closeGap.open();
                }}
              >
                {t("problem.decide.next")}
              </Button>
              <DecisionDialog
                decision={closeGap}
                title={t("problem.gap.close.title")}
                consequence={{
                  changes: [
                    t("problem.gap.close.change", { numbers }),
                    t("problem.gap.close.behind"),
                  ],
                  stays: [t("problem.gap.close.late")],
                  told: [t("staff.happen.nobody")],
                }}
                safe={t("problem.gap.safe")}
                confirm={t("problem.gap.confirm")}
                isDangerous
                onConfirm={() => {
                  const reason = note.checked();
                  if (reason !== null) closeGap.send({ deviceId, first, last, reason });
                }}
              />
            </>
          ) : (
            <OffWhy>{t("problem.gap.noRight")}</OffWhy>
          )}
        </Section>
      )}
    </>
  );
}

/** Who is on it, and the two steps that decide nothing about the parcel. */
function Owner({
  port,
  problem,
  steps,
  canTake,
}: PartProps & { port: ProblemsPort; steps: Steps; canTake: boolean }) {
  const { t } = useLanguage();
  const { may, isMe, online } = useStaff();
  const { id, version, status, reviewerId, reviewerName } = problem;
  const { take, passUp } = steps;
  if (!may("custody_exceptions.resolve")) {
    return (
      <Section title={t("problem.on.title")}>
        <OffWhy>{t("problem.readOnly")}</OffWhy>
      </Section>
    );
  }
  return (
    <Section title={t("problem.on.title")}>
      {status === "open" ? (
        <p>{t(canTake ? "problem.take.body" : "problem.objection.part")}</p>
      ) : null}
      {status === "in_review" && isMe(reviewerId) ? <p>{t("problem.mine")}</p> : null}
      {status === "in_review" && !isMe(reviewerId) ? (
        <Notice
          tone="attention"
          Icon={FileSearchOutlined}
          title={
            reviewerName
              ? t("problem.colleague.named", { name: reviewerName })
              : t("problem.colleague.title")
          }
          body={t("problem.colleague.body")}
        />
      ) : null}
      {status === "escalated" ? (
        <Notice
          tone="attention"
          Icon={RiseOutlined}
          title={t("problem.passedUp.title")}
          body={t("problem.passedUp.body")}
        />
      ) : null}
      <div className={styles.actions}>
        {status === "open" && canTake ? (
          <Button type="primary" disabled={!online} onClick={take.open}>
            {t("problem.take")}
          </Button>
        ) : null}
        {status === "escalated" ? null : (
          <Button disabled={!online} onClick={passUp.open}>
            {t("problem.passUp")}
          </Button>
        )}
      </div>
      <HandOn port={port} problem={problem} give={steps.give} putDown={steps.putDown} />
      <DecisionDialog
        decision={take}
        title={t("problem.take.title")}
        consequence={{
          changes: [t("problem.take.change")],
          stays: [t("problem.take.stay")],
          told: [t("staff.happen.nobody")],
        }}
        safe={t("problem.take.safe")}
        confirm={t("problem.take")}
        onConfirm={() => take.send({ id, version })}
      />
      <DecisionDialog
        decision={passUp}
        title={t("problem.passUp.title")}
        consequence={{
          changes: [t("problem.passUp.change")],
          stays: [t("problem.passUp.stay")],
          told: [t("staff.happen.nobody")],
        }}
        safe={t("problem.passUp.safe")}
        confirm={t("problem.passUp")}
        onConfirm={() => passUp.send({ id, version })}
      />
    </Section>
  );
}

function Content({ port, problem, steps }: PartProps & { port: ProblemsPort; steps: Steps }) {
  const { t } = useLanguage();
  const { may, isMe } = useStaff();
  const { kind, status, device, personId, objection, unlikeCorrection, parcelId } = problem;
  const isOpen = status !== "resolved";
  const mayDecide = may("custody_exceptions.resolve");
  const isOwn =
    (device?.userId != null && isMe(device.userId)) ||
    isRefusedAs(steps.settle.problem, "own_device");
  const isInvolved =
    hadAPart(problem, isMe) ||
    isRefusedAs(steps.settle.problem, "third_person_needed") ||
    isRefusedAs(steps.take.problem, "third_person_needed");
  const canDecide = isOpen && mayDecide && status !== "open" && !isGap(problem);
  const handOns = [
    { decision: steps.give, words: "give" },
    { decision: steps.putDown, words: "down" },
  ] as const;
  const news = (["take", "passUp", "askSecond", "settle", "closeGap"] as const).map((step) => {
    const words = {
      take: "take",
      passUp: "passUp",
      askSecond: "second",
      settle: "settled",
      closeGap: "gap",
    } as const;
    return (
      <DecisionNews
        key={step}
        decision={steps[step]}
        done={{
          title: t(`problem.${words[step]}.done.title`),
          body: t(`problem.${words[step]}.done.body`),
        }}
      />
    );
  });
  return (
    <>
      {news}
      {handOns.map(({ decision, words }) => (
        <DecisionNews
          key={words}
          decision={decision}
          done={{
            title: t(`handOn.${words}.done.title`),
            body: t(`handOn.${words}.done.body`),
          }}
        />
      ))}
      {isOpen ? (
        <>
          <p className={styles.question}>
            {t(
              objection
                ? `problem.objection.${objection}.question`
                : `problem.kind.${kind}.question`,
            )}
          </p>
          <p>
            {t(objection ? `problem.objection.${objection}.help` : `problem.kind.${kind}.help`)}
          </p>
          {unlikeCorrection ? (
            <Notice
              tone="attention"
              Icon={InfoCircleOutlined}
              title={t(`problem.unlike.${unlikeCorrection}`)}
              body={t("problem.unlike.body")}
            />
          ) : null}
          {isAboutMovement(problem) ? (
            <Notice
              tone="neutral"
              Icon={PauseCircleOutlined}
              title={t("problem.stays.title")}
              body={t("problem.stays.body")}
            />
          ) : null}
        </>
      ) : null}
      <div className={styles.columns}>
        <div className={styles.main}>
          {isOpen && mayDecide && kind === "rider_silent" ? (
            <WhomToCall port={port} problem={problem} />
          ) : null}
          {isOpen && personId && !objection && may("parcels.read") ? (
            <TheirParcels port={port} personId={personId} />
          ) : null}
          {isAboutNumber(problem) && parcelId && may("recipient_phones.change") ? (
            <div>
              <ButtonLink type="primary" href={numberHref(parcelId)}>
                {t("problem.number.open")}
              </ButtonLink>
            </div>
          ) : null}
          <Settled problem={problem} />
          {problem.notes.length > 0 ? <Notes notes={problem.notes} /> : null}
          {objection ? <Objection problem={problem} /> : null}
          {personId || objection ? null : <Evidence problem={problem} />}
          {isGap(problem) && isOpen ? <Gap problem={problem} steps={steps} /> : null}
          {canDecide && isOwn ? <OffWhy>{t("problem.own")}</OffWhy> : null}
          {canDecide && isInvolved ? <OffWhy>{t("problem.objection.part")}</OffWhy> : null}
          {canDecide && !isOwn && !isInvolved ? (
            <>
              {parcelId ? <OwnParcelNote /> : null}
              <Decide problem={problem} steps={steps} />
            </>
          ) : null}
        </div>
        <div className={styles.aside}>
          {isOpen ? (
            <Owner port={port} problem={problem} steps={steps} canTake={!isInvolved && !isOwn} />
          ) : null}
          <About problem={problem} />
        </div>
      </div>
    </>
  );
}

export function ProblemPage({ port, problemId }: ProblemPageProps) {
  const messages = useLanguage();
  const { t } = messages;
  const { online, onLoaded } = useStaff();
  const now = useNow();
  const format = useTimeFormat();
  const load = useCallback(
    (signal: AbortSignal) => port.load(problemId, signal),
    [port, problemId],
  );
  const record = useRecord({ load, online, onLoaded });
  const steps = useSteps(port, record, `problem:${problemId}`);
  return (
    <RecordPage
      record={record}
      name={t("problem.name")}
      back={{ href: "/problems", label: t("nav.problems") }}
      head={(problem) => ({
        title: problemTitle(problem, messages),
        tag: <StatusTag domain="custodyException" code={problem.status.toUpperCase()} />,
        detail: (
          <p className={styles.quiet}>
            {problem.dueAt !== null && !problem.settled
              ? `${t("problem.due", { when: momentWords(problem.dueAt, format, messages) })} `
              : ""}
            {`${t(problem.settled ? "problems.column.raised" : "problems.column.waiting")}: ${ageWords(problem.raisedAt, now, messages)}`}
          </p>
        ),
      })}
    >
      {(problem) => <Content port={port} problem={problem} steps={steps} />}
    </RecordPage>
  );
}
