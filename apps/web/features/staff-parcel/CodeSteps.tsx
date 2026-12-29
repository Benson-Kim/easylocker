"use client";

import { TeamOutlined } from "@ant-design/icons";
import { Button, Checkbox } from "antd";
import { useState } from "react";

import { Notice } from "../../components/Notice";
import { Section } from "../../components/Section";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { NoteField } from "../../components/staff/NoteField";
import { Options } from "../../components/staff/Options";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import type { Decision } from "../../components/staff/useDecision";
import { useKept } from "../../components/staff/useKept";
import { useNote } from "../../components/staff/useNote";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { canReplace, canSendAgain, codesNow } from "./model";
import {
  type CodeRecord,
  type ParcelStory,
  REPLACE_REASONS,
  type ReplaceReason,
  RESEND_REASONS,
  type ResendReason,
  type StaffParcelPort,
} from "./port";
import storyStyles from "./StaffParcel.module.css";
import { EventItem } from "./Story";

type InputOf<Name extends keyof StaffParcelPort> = Parameters<StaffParcelPort[Name]>[0];

export interface CodeDecisions {
  /** The code that the open question is about. */
  chosen: CodeRecord | null;
  choose: (code: CodeRecord) => void;
  sendAgain: Decision<InputOf<"sendAgain">>;
  replace: Decision<InputOf<"replace">>;
  askTwo: Decision<Extract<InputOf<"askSecond">, object>>;
  approvalId: string | null;
}

function CodeButtons({ code, decisions }: { code: CodeRecord; decisions: CodeDecisions }) {
  const { t } = useLanguage();
  const { may, online } = useStaff();
  const { choose, sendAgain, replace } = decisions;
  if (!may("access_grants.manage") || !canReplace(code)) return null;
  return (
    <div className={styles.line}>
      {canSendAgain(code) ? (
        <Button
          disabled={!online}
          onClick={() => {
            choose(code);
            sendAgain.openAbout(code.id);
          }}
        >
          {t("story.again")}
        </Button>
      ) : null}
      <Button
        disabled={!online}
        onClick={() => {
          choose(code);
          replace.openAbout(code.id);
        }}
      >
        {t("story.replace")}
      </Button>
    </div>
  );
}

/** What the commonest call is about, so it stands above the story and not somewhere in it. */
export function CodesNow({ story, decisions }: { story: ParcelStory; decisions: CodeDecisions }) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  if (story.codes === null) return null;
  const events = codesNow(story, messages, format);
  return (
    <Section title={t("story.codesNow")}>
      {events.length === 0 ? (
        <p>{t("story.codesNow.none")}</p>
      ) : (
        <ol className={storyStyles.events}>
          {events.map((event) => (
            <EventItem key={event.key} event={event}>
              {event.code ? <CodeButtons code={event.code} decisions={decisions} /> : null}
            </EventItem>
          ))}
        </ol>
      )}
      <p className={styles.quiet}>{t("story.code.hidden")}</p>
    </Section>
  );
}

/** The questions about one code. Mounted anew for each code, so no answer carries over. */
export function CodeDialogs({
  decisions,
  trackingNumber,
}: {
  decisions: CodeDecisions;
  trackingNumber: string;
}) {
  const { t } = useLanguage();
  const { chosen: code, sendAgain, replace, askTwo, approvalId } = decisions;
  const chosenId = code?.id ?? "none";
  const [again, setAgain] = useKept<ResendReason | null>(`code:${chosenId}:again`, null);
  const [why, setWhy] = useKept<ReplaceReason | null>(`code:${chosenId}:why`, null);
  const [isChecked, setIsChecked] = useState(false);
  const [isMissing, setIsMissing] = useState(false);
  const note = useNote(`code:${chosenId}:two`);
  if (!code) return null;
  const missing = isMissing ? t("story.choose") : null;
  const needsTwo =
    replace.problem?.kind === "refused" && replace.problem.code === "two_people_needed";
  return (
    <>
      <DecisionDialog
        decision={sendAgain}
        title={t("story.again.title")}
        consequence={{
          changes: [t("story.again.change")],
          stays: [t("story.again.stay")],
          told: [
            t(
              code.heldBy === "recipient"
                ? "story.again.told.recipient"
                : "story.again.told.holder",
            ),
          ],
        }}
        safe={t("story.again.safe")}
        confirm={t("story.again.confirm")}
        onConfirm={() => {
          setIsMissing(again === null);
          if (again) sendAgain.send({ codeId: code.id, reason: again });
        }}
      >
        <Options
          legend={t("story.again.why")}
          value={again}
          options={RESEND_REASONS.map((value) => ({
            value,
            label: t(`story.again.reason.${value}`),
          }))}
          problem={missing}
          onChange={setAgain}
        />
      </DecisionDialog>
      <DecisionDialog
        decision={replace}
        title={t("story.replace.title")}
        consequence={{
          changes: [t("story.replace.change"), t("story.replace.offline")],
          stays: [t("story.replace.stay")],
          told: [
            t(
              code.heldBy === "recipient"
                ? "story.again.told.recipient"
                : "story.again.told.holder",
            ),
          ],
        }}
        safe={t("story.replace.safe")}
        isNextStep={needsTwo}
        confirm={t(needsTwo ? "story.ask.confirm" : "story.replace.confirm")}
        onConfirm={() => {
          if (needsTwo) {
            replace.close();
            askTwo.openAbout(code.id);
            return;
          }
          setIsMissing(why === null);
          if (why === null) return;
          const { id: codeId, version } = code;
          replace.send({
            codeId,
            version,
            reason: why,
            isPersonChecked: isChecked,
            approvalId,
          });
        }}
      >
        {approvalId ? (
          <Notice
            tone="neutral"
            Icon={TeamOutlined}
            title={t("story.two.title")}
            body={t("story.replace.approved")}
          />
        ) : null}
        <Options
          legend={t("story.replace.why")}
          value={why}
          options={REPLACE_REASONS.map((value) => ({
            value,
            label: t(`story.replace.reason.${value}`),
          }))}
          problem={missing}
          onChange={setWhy}
        />
        <div>
          <Checkbox
            className={styles.option ?? ""}
            checked={isChecked}
            onChange={(event) => setIsChecked(event.target.checked)}
          >
            <span className={styles.strong}>{t("story.replace.checked")}</span>
            <br />
            {t("story.replace.checked.help")}
          </Checkbox>
        </div>
      </DecisionDialog>
      <DecisionDialog
        decision={askTwo}
        title={t("story.two.title")}
        consequence={{
          changes: [t("story.takeIn.change")],
          stays: [t("story.replace.stay")],
          told: [t("story.ask.told")],
        }}
        safe={t("story.ask.safe")}
        confirm={t("story.ask.confirm")}
        lookAt="/approvals"
        onConfirm={() => {
          const typed = note.checked();
          if (typed === null) return;
          const reason = t("story.two.reason", { code: trackingNumber, note: typed });
          askTwo.send({ kind: "extra_code", subjectId: code.id, reason });
        }}
      >
        <p>{t("story.two.body")}</p>
        <NoteField
          label={t("story.two.why")}
          value={note.value}
          problem={note.problem}
          longest={900}
          onChange={note.onChange}
        />
      </DecisionDialog>
    </>
  );
}
