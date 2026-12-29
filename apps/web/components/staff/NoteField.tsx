"use client";

import { Input } from "antd";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { Field } from "../Field";
import { type NoteProblem, SHORTEST_NOTE } from "./note";

export interface NoteFieldProps {
  label: string;
  value: string;
  problem: NoteProblem | null;
  shortest?: number;
  longest?: number;
  onChange: (value: string) => void;
}

/** The reason for a decision, which stays with the record for good. */
export function NoteField({
  label,
  value,
  problem,
  shortest = SHORTEST_NOTE,
  longest = 1000,
  onChange,
}: NoteFieldProps) {
  const { t } = useLanguage();
  return (
    <Field
      label={label}
      hint={t("staff.note.hint")}
      problem={problem && t(`staff.note.${problem}`, { least: shortest })}
    >
      {(control) => (
        <Input.TextArea
          {...control}
          rows={3}
          maxLength={longest}
          autoComplete="off"
          value={value}
          onChange={(event) => onChange(event.target.value)}
        />
      )}
    </Field>
  );
}
