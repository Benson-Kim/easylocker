"use client";

import { EyeInvisibleOutlined, EyeOutlined } from "@ant-design/icons";
import { Button, Input } from "antd";
import { useState } from "react";

import type { FieldControl } from "./Field";
import styles from "./SecretInput.module.css";

export interface SecretInputProps {
  control: FieldControl;
  name: string;
  /** Tells a password manager whether to fill in the old one or offer a new one. */
  autoComplete: "current-password" | "new-password";
  /** Names the button that shows what is typed. */
  showLabel: string;
  isDisabled?: boolean;
  value: string;
  onChange: (value: string) => void;
}

/** A password that can be pasted, and looked at before it is sent. */
export function SecretInput(props: SecretInputProps) {
  const { control, name, autoComplete, showLabel, isDisabled = false, value, onChange } = props;
  const [isShown, setIsShown] = useState(false);
  return (
    <div className={styles.secret}>
      <Input
        {...control}
        type={isShown ? "text" : "password"}
        name={name}
        autoComplete={autoComplete}
        maxLength={128}
        disabled={isDisabled}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
      <Button
        aria-label={showLabel}
        aria-pressed={isShown}
        icon={isShown ? <EyeInvisibleOutlined aria-hidden /> : <EyeOutlined aria-hidden />}
        onClick={() => setIsShown((shown) => !shown)}
      />
    </div>
  );
}
