"use client";

import { EditOutlined, ReloadOutlined } from "@ant-design/icons";
import { Button } from "antd";

import { useTimeFormat } from "../lib/format/TimeZoneProvider";
import { useLanguage } from "../lib/i18n/LanguageProvider";
import { type ConflictChoice, ConflictField } from "./ConflictField";
import { DetailList } from "./DetailList";
import styles from "./EditConflict.module.css";
import { FocusOnShow } from "./FocusOnShow";
import { Notice } from "./Notice";

export interface ConflictPart<Part extends string> {
  part: Part;
  label: string;
  mine: string;
  theirs: string;
}

export interface EditConflictProps<Part extends string> {
  title: string;
  /** Given the time it was saved, or a dash when nobody knows. */
  body: (time: string) => string;
  savedAt: number | null;
  /** What both of them changed. */
  parts: readonly ConflictPart<Part>[];
  /** What only the other one changed, which is taken over either way. */
  others?: readonly { label: string; value: string }[];
  choices: Partial<Record<Part, ConflictChoice>>;
  /** Set when the other one was this same person, or when things were chosen and not typed. */
  sources?: (time: string) => { mine: string; theirs: string };
  discard?: string;
  onChoose: (part: Part, choice: ConflictChoice) => void;
  onKeep: () => void;
  onDiscard: () => void;
}

/** The same record was changed twice. Nothing typed is lost, and nothing is saved yet. */
export function EditConflict<Part extends string>(props: EditConflictProps<Part>) {
  const { title, body, savedAt, parts, others = [], choices, sources, discard } = props;
  const { onChoose, onKeep, onDiscard } = props;
  const { t } = useLanguage();
  const format = useTimeFormat();
  const time = savedAt === null ? "–" : format.time(savedAt);
  return (
    <>
      <FocusOnShow>
        <Notice tone="attention" Icon={EditOutlined} title={title} body={body(time)} />
      </FocusOnShow>
      {parts.map(({ part, label, mine, theirs }) => (
        <ConflictField
          key={part}
          label={label}
          mine={mine}
          theirs={theirs}
          theirName={t("person.inTeam.inSentence")}
          theirTime={time}
          sources={sources?.(time)}
          value={choices[part] ?? "mine"}
          onChange={(choice) => onChoose(part, choice)}
        />
      ))}
      {others.length > 0 ? (
        <div className={styles.others}>
          <p>{t("recipients.clash.also")}</p>
          <DetailList items={others} />
        </div>
      ) : null}
      <div className={styles.actions}>
        <Button type="primary" icon={<ReloadOutlined aria-hidden />} onClick={onKeep}>
          {t("edit.conflict.keep")}
        </Button>
        <Button onClick={onDiscard}>{discard ?? t("edit.conflict.discard")}</Button>
      </div>
    </>
  );
}
