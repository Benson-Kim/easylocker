"use client";

import { Radio } from "antd";
import { useId } from "react";

import { useLanguage } from "../lib/i18n/LanguageProvider";
import styles from "./ConflictField.module.css";

export type ConflictChoice = "mine" | "theirs";

export interface ConflictFieldProps {
  label: string;
  mine: string;
  theirs: string;
  /** A person in the same organisation, or only the role and organisation of someone outside it. */
  theirName: string;
  theirTime: string;
  /** Where the two came from, when it was not typed or not saved by another person. */
  sources?: { mine: string; theirs: string } | undefined;
  value: ConflictChoice;
  onChange: (choice: ConflictChoice) => void;
}

export function ConflictField({
  label,
  mine,
  theirs,
  theirName,
  theirTime,
  sources,
  value,
  onChange,
}: ConflictFieldProps) {
  const { t } = useLanguage();
  const labelId = useId();
  const options = [
    {
      choice: "mine",
      heading: t("edit.conflict.useMine"),
      saved: mine,
      source: sources?.mine ?? t("edit.conflict.youTyped"),
    },
    {
      choice: "theirs",
      heading: t("edit.conflict.useTheirs"),
      saved: theirs,
      source: sources?.theirs ?? t("edit.conflict.savedBy", { name: theirName, time: theirTime }),
    },
  ] as const;
  return (
    <div>
      <p id={labelId} className={styles.label}>
        {label}
      </p>
      <Radio.Group
        className={styles.options ?? ""}
        aria-labelledby={labelId}
        value={value}
        onChange={(event) => onChange(event.target.value as ConflictChoice)}
      >
        {options.map(({ choice, heading, saved, source }) => (
          <Radio
            key={choice}
            value={choice}
            className={`${styles.option} ${choice === value ? styles.chosen : ""}`}
          >
            <span className={styles.heading}>{heading}</span>
            <span className={styles.saved}>{saved}</span>
            <span className={styles.source}>{source}</span>
          </Radio>
        ))}
      </Radio.Group>
    </div>
  );
}
