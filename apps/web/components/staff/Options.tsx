"use client";

import { Radio } from "antd";
import { useId } from "react";

import { ProblemText } from "../ProblemText";
import styles from "./Staff.module.css";

export interface OptionsProps<Value extends string> {
  legend: string;
  value: Value | null;
  options: readonly { value: Value; label: string; help?: string }[];
  problem?: string | null;
  onChange: (value: Value) => void;
}

/** One answer from a closed list. Nothing is chosen for the person. */
export function Options<Value extends string>(props: OptionsProps<Value>) {
  const { legend, value, options, problem, onChange } = props;
  const problemId = useId();
  return (
    <fieldset className={styles.fieldset} {...(problem ? { "aria-describedby": problemId } : {})}>
      <legend>{legend}</legend>
      <Radio.Group
        className={styles.options ?? ""}
        value={value}
        onChange={(event) => onChange(event.target.value as Value)}
      >
        {options.map((option) => (
          <Radio key={option.value} value={option.value} className={styles.option ?? ""}>
            <span className={option.help ? styles.strong : ""}>{option.label}</span>
            {option.help ? (
              <>
                <br />
                {option.help}
              </>
            ) : null}
          </Radio>
        ))}
      </Radio.Group>
      {problem ? <ProblemText id={problemId}>{problem}</ProblemText> : null}
    </fieldset>
  );
}
