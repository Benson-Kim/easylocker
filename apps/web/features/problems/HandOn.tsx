"use client";

import { Button } from "antd";
import { useCallback, useState } from "react";

import { Section } from "../../components/Section";
import { DecisionDialog } from "../../components/staff/DecisionDialog";
import { NoteField } from "../../components/staff/NoteField";
import { OffWhy } from "../../components/staff/OffWhy";
import { Options } from "../../components/staff/Options";
import styles from "../../components/staff/Staff.module.css";
import { useStaff } from "../../components/staff/StaffContext";
import { useAsked } from "../../components/staff/useAsked";
import type { Decision } from "../../components/staff/useDecision";
import { useNote } from "../../components/staff/useNote";
import { momentWords } from "../../components/staff/words";
import { useTimeFormat } from "../../lib/format/TimeZoneProvider";
import "../../lib/i18n/handOn";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { Colleague, Note, ProblemDetails, ProblemsPort } from "./port";

export function Notes({ notes }: { notes: readonly Note[] }) {
  const messages = useLanguage();
  const { t } = messages;
  const format = useTimeFormat();
  if (notes.length === 0) return null;
  return (
    <Section title={t("handOn.notes")}>
      <ul className={styles.cards}>
        {notes.map(({ kind, text, byName, toName, at }) => (
          <li key={`${kind}-${at}`} className={styles.card}>
            <span className={styles.quiet}>
              {t(`handOn.notes.${kind}`, {
                by: byName ?? t("staff.colleague"),
                to: toName ?? t("staff.colleague"),
                when: momentWords(at, format, messages),
              })}
            </span>
            <span>{text}</span>
          </li>
        ))}
      </ul>
    </Section>
  );
}

export interface HandOnProps {
  port: Pick<ProblemsPort, "colleagues">;
  problem: ProblemDetails;
  give: Decision<Parameters<ProblemsPort["handOver"]>[0]>;
  putDown: Decision<Parameters<ProblemsPort["putDown"]>[0]>;
}

/** Whoever goes home, falls ill or cannot decide leaves it with what they know. */
export function HandOn({ port, problem, give, putDown }: HandOnProps) {
  const { t, plural } = useLanguage();
  const { isMe, online } = useStaff();
  const { id, version, status, reviewerId } = problem;
  const note = useNote(`problem:${id}:handOn`);
  const [to, setTo] = useState<string | null>(null);
  const [isMissing, setIsMissing] = useState(false);
  const { state, ask } = useAsked<readonly Colleague[]>(
    useCallback((signal: AbortSignal) => port.colleagues(signal), [port]),
  );
  const others =
    state.kind === "known"
      ? state.value.filter((one) => one.id !== reviewerId && !isMe(one.id))
      : null;
  const field = (
    <NoteField
      label={t("handOn.note")}
      value={note.value}
      problem={note.problem}
      onChange={note.onChange}
    />
  );
  return (
    <>
      <div className={styles.actions}>
        <Button
          disabled={!online}
          onClick={() => {
            void ask();
            setIsMissing(false);
            give.open();
          }}
        >
          {t("handOn.give")}
        </Button>
        {status === "in_review" ? (
          <Button disabled={!online} onClick={putDown.open}>
            {t("handOn.down")}
          </Button>
        ) : null}
      </div>
      <DecisionDialog
        decision={give}
        title={t("handOn.give.title")}
        consequence={{
          changes: [t("handOn.give.change")],
          stays: [t("handOn.give.stay")],
          told: [t("handOn.give.told")],
        }}
        safe={t("handOn.keep")}
        confirm={t("handOn.give.confirm")}
        onConfirm={() => {
          const said = note.checked();
          setIsMissing(to === null);
          if (to !== null && said !== null) give.send({ id, version, to, note: said });
        }}
      >
        {others === null ? (
          <p role="status">{t(state.kind === "failed" ? "handOn.to.unread" : "staff.loading")}</p>
        ) : others.length === 0 ? (
          <OffWhy>{t("handOn.to.none")}</OffWhy>
        ) : (
          <Options
            legend={t("handOn.to")}
            value={to}
            options={others.map(({ id: value, name, tasks }) => ({
              value,
              label: plural("handOn.to.on", tasks, { name }),
            }))}
            problem={isMissing ? t("handOn.to.missing") : null}
            onChange={(next) => {
              setTo(next);
              setIsMissing(false);
            }}
          />
        )}
        {field}
      </DecisionDialog>
      <DecisionDialog
        decision={putDown}
        title={t("handOn.down.title")}
        consequence={{
          changes: [t("handOn.down.change")],
          stays: [t("handOn.give.stay")],
          told: [t("staff.happen.nobody")],
        }}
        safe={t("handOn.keep")}
        confirm={t("handOn.down.confirm")}
        onConfirm={() => {
          const said = note.checked();
          if (said !== null) putDown.send({ id, version, note: said });
        }}
      >
        {field}
      </DecisionDialog>
    </>
  );
}
