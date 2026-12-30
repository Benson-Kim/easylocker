"use client";

import { WarningOutlined } from "@ant-design/icons";
import { Button } from "antd";

import { Notice } from "../../components/Notice";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { NoteField } from "../../components/staff/NoteField";
import { useStaff } from "../../components/staff/StaffContext";
import type { Decision } from "../../components/staff/useDecision";
import { useNote } from "../../components/staff/useNote";
import { momentWords } from "../../components/staff/words";
import { useNow } from "../../lib/clock/ClockProvider";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import "../../lib/i18n/ourWord";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { OurWord as Word } from "../problems/port";
import type { StaffParcelPort } from "./port";

export interface OurWordProps {
  parcelId: string;
  word: Word;
  never: Decision<Parameters<StaffParcelPort["neverGotIt"]>[0]>;
}

/** Nothing but our own record says that the recipient has this parcel. */
export function OurWord({ parcelId, word, never }: OurWordProps) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  const now = useNow();
  const { isMe, may, online } = useStaff();
  const note = useNote(`parcel:${parcelId}:never`);
  const { people, writtenAt, objectUntil, said, isUndone, mayStillChange } = word;
  const who = people
    .map(({ id, name }) => (isMe(id) ? t("staff.you") : (name ?? t("staff.colleague"))))
    .join(", ");
  const standing = isUndone
    ? t("ourWord.undone")
    : said
      ? t("ourWord.denied")
      : now < objectUntil
        ? t("ourWord.until", { when: momentWords(objectUntil, format, messages) })
        : t(mayStillChange ? "ourWord.unheard" : "ourWord.final");
  const written = t("ourWord.written", { when: momentWords(writtenAt, format, messages), who });
  const canSay = !isUndone && said === null && may("custody_exceptions.resolve");
  return (
    <>
      <DecisionNews
        decision={never}
        done={{ title: t("ourWord.never.done.title"), body: t("ourWord.never.done.body") }}
      />
      <Notice
        tone="attention"
        Icon={WarningOutlined}
        title={t("ourWord.title")}
        body={`${t("ourWord.body")} ${written} ${standing}`}
        action={
          canSay ? (
            <Button disabled={!online} onClick={never.open}>
              {t("ourWord.never")}
            </Button>
          ) : undefined
        }
      />
      <DecisionDialog
        decision={never}
        title={t("ourWord.never.title")}
        consequence={{
          changes: [t("ourWord.never.change")],
          stays: [t("ourWord.never.stay")],
          told: [t("ourWord.never.told")],
        }}
        safe={t("ourWord.never.safe")}
        confirm={t("ourWord.never.confirm")}
        onConfirm={() => {
          const heard = note.checked();
          if (heard !== null) never.send({ parcelId, note: heard });
        }}
      >
        <p>{t("ourWord.never.first")}</p>
        <NoteField
          label={t("ourWord.never.note")}
          value={note.value}
          problem={note.problem}
          onChange={note.onChange}
        />
      </DecisionDialog>
    </>
  );
}
