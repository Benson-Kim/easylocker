"use client";

import { CheckCircleOutlined, PhoneOutlined, WarningOutlined } from "@ant-design/icons";
import { Select } from "antd";
import { useCallback, useMemo, useState } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { Field } from "../../components/Field";
import { RouteLink } from "../../components/RouteLink";
import { Section } from "../../components/Section";
import { Chips } from "../../components/staff/Chips";
import { useStaff } from "../../components/staff/StaffContext";
import { OffWhy } from "../../components/staff/OffWhy";
import { type StaffColumn, StaffList, type StaffRow } from "../../components/staff/StaffList";
import styles from "../../components/staff/Staff.module.css";
import { ageWords, momentWords, shortId } from "../../components/staff/words";
import { StatusTag } from "../../components/StatusTag";
import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import "../../lib/i18n/calls";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { usePaged } from "../../lib/usePaged";
import { problemHref, problemTitle } from "./model";
import {
  type Problem,
  type ProblemCounts,
  type ProblemFilter,
  type ProblemStatus,
  PROBLEM_KINDS,
  PROBLEM_STATUSES,
  type ProblemsPort,
  type UrgentProblems,
  WHOSE,
} from "./port";

export interface ProblemListProps {
  port: ProblemsPort;
  filter: ProblemFilter;
  onFilter: (filter: ProblemFilter) => void;
}

type Row = StaffRow & { problem: Problem };

function useColumns(): StaffColumn<Row>[] {
  const messages = useLanguage();
  const { t } = messages;
  const { isMe } = useStaff();
  const now = useNow();
  const format = useTimeFormat();
  return useMemo(
    () => [
      {
        key: "about",
        title: t("problems.column.parcel"),
        cell: ({ problem: { parcelId, deviceId, personId } }) =>
          parcelId ? (
            <RouteLink href={`/parcels/${encodeURIComponent(parcelId)}`} className={styles.link}>
              {t("problems.openParcel")}
            </RouteLink>
          ) : deviceId ? (
            `${t("problems.column.device")} ${shortId(deviceId)}`
          ) : (
            t(personId ? "calls.about.person" : "staff.notKnown")
          ),
      },
      {
        key: "waiting",
        title: t("problems.column.waiting"),
        cell: ({ problem: { raisedAt, dueAt, settled } }) => (
          <>
            {ageWords(raisedAt, settled?.at ?? now, messages)}
            {dueAt === null || settled ? null : (
              <span className={styles.quiet}>
                {`. ${t("calls.due", { when: momentWords(dueAt, format, messages) })}`}
              </span>
            )}
          </>
        ),
      },
      {
        key: "owner",
        title: t("problems.column.owner"),
        cell: ({ problem: { reviewerId, reviewerName } }) =>
          reviewerId === null
            ? t("staff.nobody")
            : isMe(reviewerId)
              ? t("staff.you")
              : (reviewerName ?? t("staff.colleague")),
      },
      {
        key: "status",
        title: t("problems.column.status"),
        isPlain: true,
        cell: ({ problem }) => (
          <StatusTag domain="custodyException" code={problem.status.toUpperCase()} />
        ),
      },
    ],
    [t, messages, isMe, now, format],
  );
}

/** The list starts with the oldest, and a call that cannot wait would stand at its end. */
function CallFirst({ urgent }: { urgent: UrgentProblems | null }) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const now = useNow();
  if (urgent === null) return <OffWhy>{t("calls.unread")}</OffWhy>;
  if (urgent.problems.length === 0) return null;
  return (
    <Section title={t("calls.first")}>
      <ul className={styles.cards}>
        {urgent.problems.map((problem) => {
          const isLate = problem.dueAt !== null && problem.dueAt < now;
          return (
            <li key={problem.id} className={styles.card}>
              <RouteLink
                href={problemHref(problem.id)}
                className={`${styles.link} ${styles.strong}`}
              >
                {problemTitle(problem, messages)}
              </RouteLink>
              {problem.dueAt === null ? null : (
                <span className={styles.point}>
                  {isLate ? <WarningOutlined aria-hidden /> : <PhoneOutlined aria-hidden />}
                  <span>
                    {t(isLate ? "calls.late" : "calls.by", {
                      when: momentWords(problem.dueAt, format, messages),
                    })}
                  </span>
                </span>
              )}
            </li>
          );
        })}
      </ul>
      <p className={styles.quiet}>
        {`${urgent.hasMore ? `${t("calls.more")} ` : ""}${t("calls.first.body")}`}
      </p>
    </Section>
  );
}

/** They come with a first page, and stay as they were while somebody reads on. */
function useCounts(latest: ProblemCounts | null | undefined): ProblemCounts | null | undefined {
  const [kept, setKept] = useState(latest);
  if (latest !== undefined && latest !== kept) setKept(latest);
  return latest === undefined ? kept : latest;
}

export function ProblemList({ port, filter, onFilter }: ProblemListProps) {
  const messages = useLanguage();
  const { t, plural } = messages;
  const { online, onLoaded } = useStaff();
  const { status, kind, whose } = filter;
  const load = useCallback(
    (cursor: string | null, signal: AbortSignal) =>
      port.list({ status, kind, whose }, cursor, signal),
    [port, status, kind, whose],
  );
  const list = usePaged({ load, online, onLoaded });
  const columns = useColumns();
  const { state, paging } = list;
  const problems = state.kind === "ready" ? state.value.problems : [];
  const rows = problems.map((problem) => ({
    key: problem.id,
    href: problemHref(problem.id),
    title: problemTitle(problem, messages),
    problem,
  }));
  const urgent = state.kind === "ready" ? state.value.urgent : undefined;
  const counted = useCounts(state.kind === "ready" ? state.value.counts : undefined);
  const viewWords = (value: ProblemStatus) => {
    const view = t(`problems.view.${value}`);
    return counted && value !== "resolved"
      ? t("problems.counted", { view, count: counted[value] })
      : view;
  };
  const next = urgent?.problems[0]?.id ?? problems[0]?.id;
  return (
    <StaffList
      title={t("nav.problems")}
      first={t("problems.kind")}
      intro={`${t("problems.intro")} ${
        rows.length === 0
          ? ""
          : t(status === "resolved" ? "problems.newestFirst" : "problems.dueFirst")
      }`.trim()}
      list={list}
      rows={rows}
      columns={columns}
      action={
        next && status === "open" && paging.page === 1 ? (
          <ButtonLink type="primary" href={problemHref(next)}>
            {t("problems.first")}
          </ButtonLink>
        ) : undefined
      }
      controls={
        <>
          {urgent === undefined ? null : <CallFirst urgent={urgent} />}
          {counted === null ? <OffWhy>{t("problems.uncounted")}</OffWhy> : null}
          {counted && counted.overdue > 0 ? (
            <p className={styles.point}>
              <WarningOutlined aria-hidden />
              <span>{plural("problems.overdue", counted.overdue)}</span>
            </p>
          ) : null}
          <Chips
            label={t("problems.view")}
            value={status}
            options={PROBLEM_STATUSES.map((value) => ({
              value,
              label: viewWords(value),
            }))}
            isDisabled={!online}
            onChange={(next) => onFilter({ status: next, kind, whose })}
          />
          <Chips
            label={t("problems.whose")}
            value={whose}
            options={WHOSE.map((value) => ({
              value,
              label:
                counted && value === "me"
                  ? t("problems.counted", { view: t("problems.whose.me"), count: counted.mine })
                  : t(`problems.whose.${value}`),
            }))}
            isDisabled={!online}
            onChange={(next) => onFilter({ status, kind, whose: next })}
          />
          <Field label={t("problems.kind")}>
            {(control) => (
              <Select<ProblemFilter["kind"] | "any">
                {...control}
                value={kind ?? "any"}
                disabled={!online}
                popupMatchSelectWidth={false}
                onChange={(next) => onFilter({ status, whose, kind: next === "any" ? null : next })}
                options={[
                  { value: "any", label: t("problems.kind.any") },
                  ...PROBLEM_KINDS.map((value) => ({
                    value,
                    label: t(`problem.kind.${value}.title`),
                  })),
                ]}
              />
            )}
          </Field>
        </>
      }
      nothing={{
        Icon: CheckCircleOutlined,
        title: t("problems.empty.title"),
        body: t(
          whose === "me"
            ? "problems.none.mine"
            : status === "open"
              ? "problems.empty.waiting"
              : "problems.empty.body",
        ),
      }}
    />
  );
}
