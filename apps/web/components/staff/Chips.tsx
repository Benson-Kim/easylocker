"use client";

import { CheckOutlined } from "@ant-design/icons";

import styles from "./Staff.module.css";

export interface ChipsProps<Value extends string> {
  label: string;
  value: Value;
  options: readonly { value: Value; label: string }[];
  isDisabled?: boolean;
  onChange: (value: Value) => void;
}

/** One view out of several. They wrap, so that long words in either language never scroll. */
export function Chips<Value extends string>(props: ChipsProps<Value>) {
  const { label, value, options, isDisabled = false, onChange } = props;
  return (
    <div role="group" aria-label={label} className={styles.chips}>
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          className={styles.chip}
          aria-pressed={option.value === value}
          disabled={isDisabled}
          onClick={() => onChange(option.value)}
        >
          {option.value === value ? <CheckOutlined aria-hidden /> : null}
          {option.label}
        </button>
      ))}
    </div>
  );
}
