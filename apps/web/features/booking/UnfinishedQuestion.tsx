"use client";

import { EditOutlined } from "@ant-design/icons";
import { Button } from "antd";

import { StateMessage } from "../../components/StateMessage";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { Question } from "./opening";

export interface UnfinishedQuestionProps {
  question: Question;
  onGoOn: () => void;
  onGiveUp: () => void;
}

/** Asked before another booking takes the place of one that was never finished. */
export function UnfinishedQuestion({ question, onGoOn, onGiveUp }: UnfinishedQuestionProps) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const { unfinished, isStoredToo, otherwise } = question;
  const { changedAt } = unfinished;
  const name = unfinished.draft.form.name.trim();
  const when = t("reference.at", { date: format.date(changedAt), time: format.time(changedAt) });
  return (
    <StateMessage
      Icon={EditOutlined}
      title={name ? t("book.unfinished.title", { name }) : t("book.unfinished.titleUnnamed")}
      actions={
        <>
          <Button type="primary" onClick={onGoOn}>
            {t("book.unfinished.goOn")}
          </Button>
          <Button onClick={onGiveUp}>
            {t(otherwise.draft ? "book.unfinished.openOther" : "book.unfinished.startAgain")}
          </Button>
        </>
      }
    >
      <p>{t("book.unfinished.body", { when })}</p>
      <p>{t(isStoredToo ? "book.unfinished.keepsDraft" : "book.unfinished.deletes")}</p>
    </StateMessage>
  );
}
