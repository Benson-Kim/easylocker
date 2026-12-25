"use client";

import { CheckOutlined, CopyOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useState } from "react";

import { useLanguage } from "../lib/i18n/LanguageProvider";
import styles from "./CopyButton.module.css";

type CopyState = "ready" | "copied" | "failed";

async function copy(text: string): Promise<CopyState> {
  try {
    await navigator.clipboard.writeText(text);
    return "copied";
  } catch {
    return "failed";
  }
}

export function CopyButton({ text }: { text: string }) {
  const { t } = useLanguage();
  const [state, setState] = useState<CopyState>("ready");
  const copied = state === "copied";
  return (
    <span className={styles.copy}>
      <Button
        icon={copied ? <CheckOutlined aria-hidden /> : <CopyOutlined aria-hidden />}
        onClick={() => void copy(text).then(setState)}
      >
        <span aria-live="polite">{t(copied ? "action.copied" : "action.copy")}</span>
      </Button>
      <span role="status">{state === "failed" ? t("reference.copyFailed") : null}</span>
    </span>
  );
}
