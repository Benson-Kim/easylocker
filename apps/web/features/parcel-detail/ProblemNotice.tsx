"use client";

import {
  CheckCircleFilled,
  CloseCircleFilled,
  QuestionCircleOutlined,
  SyncOutlined,
} from "@ant-design/icons";

import { Notice } from "../../components/Notice";
import { formatReference } from "../../lib/format/reference";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { ActionProblem } from "./model";

export function ProblemNotice({ problem }: { problem: ActionProblem }) {
  const { t } = useLanguage();
  const reference =
    problem.kind === "broken" && problem.reference
      ? t("sync.refused.reference", { reference: formatReference(problem.reference) })
      : "";
  const icons = {
    changed: SyncOutlined,
    tooLate: CloseCircleFilled,
    placeFull: CloseCircleFilled,
    placeClosed: CloseCircleFilled,
    alreadySaid: CheckCircleFilled,
    unknown: QuestionCircleOutlined,
    broken: CloseCircleFilled,
  } as const;
  const tones = {
    changed: "attention",
    tooLate: "failed",
    placeFull: "failed",
    placeClosed: "failed",
    alreadySaid: "done",
    unknown: "unknown",
    broken: "failed",
  } as const;
  return (
    <Notice
      tone={tones[problem.kind]}
      Icon={icons[problem.kind]}
      title={t(`parcel.action.${problem.kind}.title`)}
      body={`${t(`parcel.action.${problem.kind}.body`)} ${reference}`.trim()}
    />
  );
}
