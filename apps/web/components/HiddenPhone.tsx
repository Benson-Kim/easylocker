"use client";

import { Button } from "antd";
import { useState } from "react";

import { formatPhone } from "../lib/format/phone";
import { useLanguage } from "../lib/i18n/LanguageProvider";
import styles from "./HiddenPhone.module.css";

export interface HiddenPhoneProps {
  phone: string;
  /** Whose number it is, for a list with many of them. */
  name?: string;
  /** What stands there until the number is asked for. Never a digit of a buyer’s number. */
  instead?: string;
}

/**
 * A number that somebody has to ask for. The last digits of a buyer’s number are a check at the
 * counter and on the buyer’s own page, so a picture of this page must not hold any of them.
 */
export function HiddenPhone({ phone, name, instead }: HiddenPhoneProps) {
  const { t } = useLanguage();
  const [isShown, setIsShown] = useState(false);
  const action = t(isShown ? "phone.hide" : "phone.show");
  return (
    <span className={styles.line}>
      <span aria-live="polite">
        {isShown ? formatPhone(phone) : (instead ?? t("phone.hidden"))}
      </span>
      <Button
        {...(name ? { "aria-label": `${action}: ${name}` } : {})}
        onClick={() => setIsShown((before) => !before)}
      >
        {action}
      </Button>
    </span>
  );
}
