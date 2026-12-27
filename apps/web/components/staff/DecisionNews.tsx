"use client";

import { CheckCircleFilled, QuestionCircleOutlined, SyncOutlined } from "@ant-design/icons";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import focus from "../FocusOnShow.module.css";
import { Notice } from "../Notice";
import { TroubleNotice } from "./TroubleNotice";
import type { ShownDecision } from "./useDecision";

const lostLooks = {
  moved: { tone: "attention", Icon: SyncOutlined },
  same: { tone: "neutral", Icon: SyncOutlined },
  notShown: { tone: "unknown", Icon: QuestionCircleOutlined },
  stillUnknown: { tone: "unknown", Icon: QuestionCircleOutlined },
} as const;

export interface DecisionNewsProps {
  decision: ShownDecision;
  done: { title: string; body: string };
}

/** What became of a decision, above the record it was about. */
export function DecisionNews({ decision, done }: DecisionNewsProps) {
  const { isDone, moved, lost, news } = decision;
  const { t } = useLanguage();
  if (!isDone && !moved && !lost) return null;
  return (
    <div ref={news} tabIndex={-1} className={focus.box}>
      {isDone ? (
        <Notice tone="done" Icon={CheckCircleFilled} {...done} />
      ) : moved ? (
        <TroubleNotice trouble={moved} />
      ) : lost ? (
        <Notice
          {...lostLooks[lost]}
          title={t(`staff.lost.${lost}.title`)}
          body={t(`staff.lost.${lost}.body`)}
        />
      ) : null}
    </div>
  );
}
