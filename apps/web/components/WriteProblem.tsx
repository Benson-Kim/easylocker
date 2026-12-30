"use client";

import {
  ClockCircleOutlined,
  CloseCircleFilled,
  LockOutlined,
  QuestionCircleOutlined,
  SyncOutlined,
} from "@ant-design/icons";

import { formatReference } from "../lib/format/reference";
import { useTimeFormat } from "../lib/format/TimeZoneProvider";
import { useLanguage } from "../lib/i18n/LanguageProvider";
import { Notice } from "./Notice";

export type WriteTrouble =
  | { kind: "changed" }
  | { kind: "gone" }
  | { kind: "noPermission" }
  | { kind: "tooMany"; until: number | null }
  | { kind: "unknown"; isAction?: boolean }
  | { kind: "broken"; reference: string | null }
  | { kind: "notFetched"; reference: string | null };

const looks = {
  changed: { tone: "attention", Icon: SyncOutlined },
  gone: { tone: "failed", Icon: CloseCircleFilled },
  noPermission: { tone: "attention", Icon: LockOutlined },
  tooMany: { tone: "attention", Icon: ClockCircleOutlined },
  unknown: { tone: "unknown", Icon: QuestionCircleOutlined },
  broken: { tone: "failed", Icon: CloseCircleFilled },
  notFetched: { tone: "failed", Icon: CloseCircleFilled },
} as const;

/** Why something was not saved, or why nobody can say yet whether it was. */
export function WriteProblem({ problem }: { problem: WriteTrouble }) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const { kind } = problem;
  /** Nothing is saved by signing out, so the words speak of what was done. */
  const isAction = problem.kind === "unknown" && problem.isAction === true;
  const more =
    "reference" in problem && problem.reference
      ? t("sync.refused.reference", { reference: formatReference(problem.reference) })
      : problem.kind === "tooMany" && problem.until !== null
        ? t("signIn.waitUntil", { time: format.time(problem.until) })
        : "";
  return (
    <Notice
      {...looks[kind]}
      title={t(isAction ? "parcel.action.unknown.title" : `write.${kind}.title`)}
      body={
        isAction ? t("parcel.action.unknown.body") : `${t(`write.${kind}.body`)} ${more}`.trim()
      }
    />
  );
}
