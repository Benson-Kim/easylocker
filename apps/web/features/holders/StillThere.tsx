"use client";

import { Button } from "antd";
import { useState } from "react";

import { ProblemText } from "../../components/ProblemText";
import { Section } from "../../components/Section";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { DecisionNews } from "../../components/staff/DecisionNews";
import { NoteField } from "../../components/staff/NoteField";
import { Options } from "../../components/staff/Options";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { useDecision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useNote } from "../../components/staff/useNote";
import "../../lib/i18n/ourWord";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { sideWords } from "./model";
import { type HolderFacts, type HoldersPort, WAYS_TO_KNOW, type WayToKnow } from "./port";

const LONGEST_NOTE = 900;

export interface StillThereProps {
  facts: HolderFacts;
  port: Pick<HoldersPort, "write">;
  onAsked: (approvalId: string) => void;
}

/** The one way back out of a delivery: our staff wrote it, its recipient denies it, and two people
 * find that the parcel never left. */
export function StillThere({ facts, port, onAsked }: StillThereProps) {
  const messages = useLanguage();
  const { t } = messages;
  const { online } = useStaff();
  const { story, places, riders } = facts;
  const { id } = story.parcel;
  const here = `parcel:${id}:stillThere`;
  const note = useNote(here);
  const [how, setHow] = useKept<WayToKnow | null>(`${here}:how`, null);
  const [isAsked, setIsAsked] = useState(false);
  const asking = useDecision<Parameters<HoldersPort["write"]>[0], { approvalId: string }>({
    step: `${here}:ask`,
    write: port.write,
    record: null,
    onDone: ({ approvalId }) => {
      note.clear();
      onAsked(approvalId);
    },
  });
  const giver = story.ourWord?.giver;
  if (!giver) return null;
  const names = Object.fromEntries([...places, ...(riders ?? [])].map((one) => [one.id, one]));
  const name = sideWords(giver, names, messages);
  const review = () => {
    setIsAsked(true);
    if (note.checked() !== null && how !== null) asking.open();
  };
  return (
    <>
      <DecisionNews
        decision={asking}
        done={{ title: t("story.asked.title"), body: t("story.asked.body") }}
      />
      <Section title={t("stillThere.with", { name })}>
        <p>{t("stillThere.intro")}</p>
        <p className={styles.quiet}>{t("stillThere.first")}</p>
        <Options
          legend={t("holder.how")}
          value={how}
          options={WAYS_TO_KNOW.map((value) => ({ value, label: t(`holder.how.${value}`) }))}
          problem={null}
          onChange={setHow}
        />
        {isAsked && how === null ? <ProblemText>{t("holder.how.problem")}</ProblemText> : null}
        <NoteField
          label={t("holder.evidence")}
          value={note.value}
          problem={note.problem}
          longest={LONGEST_NOTE}
          onChange={note.onChange}
        />
        <div>
          <Button type="primary" disabled={!online} onClick={review}>
            {t("staff.save")}
          </Button>
        </div>
      </Section>
      <DecisionDialog
        decision={asking}
        title={t("stillThere.ask.title", { name })}
        lookAt="/approvals"
        consequence={{
          changes: [t("holder.ask.change"), t("stillThere.then")],
          stays: [t("stillThere.stay")],
          told: [t("story.ask.told")],
        }}
        safe={t("holder.ask.safe")}
        confirm={t("setting.ask")}
        onConfirm={() => {
          const said = note.checked();
          if (said === null || how === null) return;
          asking.send({
            ...{ parcelId: id, to: giver, happenedAt: facts.asOf },
            evidence: t("holder.evidence.said", { how: t(`holder.how.${how}`), note: said }),
            ...{ hasAskedBuyer: false, correctsLastHandoff: false },
          });
        }}
      />
    </>
  );
}
