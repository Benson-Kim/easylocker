"use client";

import { Segmented } from "antd";
import { useId } from "react";

import styles from "./Choice.module.css";

export interface ChoiceProps<Value extends string> {
  /** Read by screen readers. Sighted people see the choices themselves. */
  label: string;
  value: Value;
  options: readonly { value: Value; label: string }[];
  onChange: (value: Value) => void;
  isDisabled?: boolean;
}

/** One of a few views of the same thing. */
export function Choice<Value extends string>(props: ChoiceProps<Value>) {
  const { label, value, options, onChange, isDisabled = false } = props;
  const name = useId();
  return (
    <Segmented<Value>
      className={styles.track ?? ""}
      aria-label={label}
      // The choices are the stops. The group itself would be one more that does nothing.
      tabIndex={-1}
      name={name}
      disabled={isDisabled}
      value={value}
      options={[...options]}
      onChange={onChange}
    />
  );
}
