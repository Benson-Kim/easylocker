"use client";

import { CheckCircleOutlined } from "@ant-design/icons";
import { Select } from "antd";
import { useCallback, useMemo } from "react";

import { ButtonLink } from "../../components/ButtonLink";
import { Field } from "../../components/Field";
import { RouteLink } from "../../components/RouteLink";
import { Chips } from "../../components/staff/Chips";
import { useStaff } from "../../components/staff/StaffContext";
import { type StaffColumn, StaffList, type StaffRow } from "../../components/staff/StaffList";
import styles from "../../components/staff/Staff.module.css";
import { ageWords, shortId } from "../../components/staff/words";
import { StatusTag } from "../../components/StatusTag";
import { useNow } from "../../lib/clock/ClockProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { usePaged } from "../../lib/usePaged";
import { inOrder, problemHref, problemTitle } from "./model";
import {
  type Problem,
  type ProblemFilter,
  PROBLEM_KINDS,
  PROBLEM_STATUSES,
  type ProblemsPort,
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
  return useMemo(
    () => [
      {
        key: "about",
        title: t("problems.column.parcel"),
        cell: ({ problem: { parcelId, deviceId } }) =>
          parcelId ? (
            <RouteLink href={`/parcels/${encodeURIComponent(parcelId)}`} className={styles.link}>
              {t("problems.openParcel")}
            </RouteLink>
          ) : deviceId ? (
            `${t("problems.column.device")} ${shortId(deviceId)}`
          ) : (
            t("staff.notKnown")
          ),
      },
      {
        key: "waiting",
        title: t("problems.column.waiting"),
        cell: ({ problem }) => ageWords(problem.raisedAt, problem.settled?.at ?? now, messages),
      },
      {
        key: "owner",
        title: t("problems.column.owner"),
        cell: ({ problem: { reviewerId } }) =>
          t(
            reviewerId === null
              ? "staff.nobody"
              : isMe(reviewerId)
                ? "staff.you"
                : "staff.colleague",
          ),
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
    [t, messages, isMe, now],
  );
}

export function ProblemList({ port, filter, onFilter }: ProblemListProps) {
  const messages = useLanguage();
  const { t } = messages;
  const { online, onLoaded } = useStaff();
  const { status, kind } = filter;
  const load = useCallback(
    (cursor: string | null, signal: AbortSignal) => port.list({ status, kind }, cursor, signal),
    [port, status, kind],
  );
  const list = usePaged({ load, online, onLoaded });
  const columns = useColumns();
  const { state, paging } = list;
  const isWhole = paging.page === 1 && paging.next === null;
  const problems = state.kind === "ready" ? inOrder(state.value.problems, isWhole) : [];
  const rows = problems.map((problem) => ({
    key: problem.id,
    href: problemHref(problem.id),
    title: problemTitle(problem, messages),
    problem,
  }));
  const [first] = rows;
  return (
    <StaffList
      title={t("nav.problems")}
      first={t("problems.kind")}
      intro={`${t("problems.intro")} ${
        rows.length === 0 ? "" : t(isWhole ? "staff.list.oldestFirst" : "staff.list.newestFirst")
      }`.trim()}
      list={list}
      rows={rows}
      columns={columns}
      action={
        first && status === "open" && isWhole ? (
          <ButtonLink type="primary" href={first.href}>
            {t("problems.first")}
          </ButtonLink>
        ) : undefined
      }
      controls={
        <>
          <Chips
            label={t("problems.view")}
            value={status}
            options={PROBLEM_STATUSES.map((value) => ({
              value,
              label: t(`problems.view.${value}`),
            }))}
            isDisabled={!online}
            onChange={(next) => onFilter({ status: next, kind })}
          />
          <Field label={t("problems.kind")}>
            {(control) => (
              <Select<ProblemFilter["kind"] | "any">
                {...control}
                value={kind ?? "any"}
                disabled={!online}
                popupMatchSelectWidth={false}
                onChange={(next) => onFilter({ status, kind: next === "any" ? null : next })}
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
        body: t(status === "open" ? "problems.empty.waiting" : "problems.empty.body"),
      }}
    />
  );
}
