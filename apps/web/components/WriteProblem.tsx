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
  | { kind: "unknown" }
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
  const more =
    "reference" in problem && problem.reference
      ? t("sync.refused.reference", { reference: formatReference(problem.reference) })
      : problem.kind === "tooMany" && problem.until !== null
        ? t("signIn.waitUntil", { time: format.time(problem.until) })
        : "";
  return (
    <Notice
      {...looks[kind]}
      title={t(`write.${kind}.title`)}
      body={`${t(`write.${kind}.body`)} ${more}`.trim()}
    />
  );
}
