"use client";

import { Select } from "antd";

import { Field } from "../../components/Field";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { choiceWords } from "./model";
import type { Choice } from "./port";

export interface ChoiceFieldProps {
  label: string;
  hint?: string;
  choices: readonly Choice[];
  value: string | null;
  problem: string | null;
  onChange: (id: string) => void;
}

/** One place or person of many, found by typing a part of the name. */
export function ChoiceField(props: ChoiceFieldProps) {
  const { label, hint, choices, value, problem, onChange } = props;
  const words = useLanguage();
  const { t } = words;
  return (
    <Field label={label} hint={hint} problem={problem}>
      {(control) => (
        <Select
          {...control}
          showSearch={{ optionFilterProp: "label" }}
          placeholder={t("holder.choose")}
          notFoundContent={t("holder.noMatch")}
          value={value}
          options={choices.map((one) => ({
            value: one.id,
            label: choiceWords(one, choices, words),
          }))}
          onChange={onChange}
        />
      )}
    </Field>
  );
}
