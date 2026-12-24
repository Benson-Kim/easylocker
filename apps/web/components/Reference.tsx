"use client";

import { CheckOutlined, CopyOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { useState } from "react";

import { formatReference } from "../lib/format/reference";
import { useTimeFormat } from "../lib/format/TimeZoneProvider";
import { useLanguage } from "../lib/i18n/LanguageProvider";
import styles from "./Reference.module.css";

export interface ReferenceProps {
  code: string;
  at: number;
}

type CopyState = "ready" | "copied" | "failed";

async function copy(text: string): Promise<CopyState> {
  try {
    await navigator.clipboard.writeText(text);
    return "copied";
  } catch {
    return "failed";
  }
}

export function Reference({ code, at }: ReferenceProps) {
  const { t } = useLanguage();
  const format = useTimeFormat();
  const [state, setState] = useState<CopyState>("ready");
  const shown = formatReference(code);
  const copied = state === "copied";
  return (
    <div>
      <div className={styles.box}>
        <div>
          <p className={styles.quiet}>{t("reference.label")}</p>
          <p className={styles.code}>{shown}</p>
          <p className={styles.quiet}>
            {t("reference.at", { date: format.date(at), time: format.time(at) })}
          </p>
        </div>
        <Button
          icon={copied ? <CheckOutlined aria-hidden /> : <CopyOutlined aria-hidden />}
          onClick={() => void copy(shown.replace("\u00a0", " ")).then(setState)}
        >
          <span aria-live="polite">{t(copied ? "action.copied" : "action.copy")}</span>
        </Button>
      </div>
      <p role="status">{state === "failed" ? t("reference.copyFailed") : null}</p>
    </div>
  );
}
