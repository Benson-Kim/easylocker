"use client";

import { Button } from "antd";
import { useState } from "react";

import { formatPhone } from "../../lib/format/phone";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import styles from "./Staff.module.css";

const DIGITS_SHOWN = 3;

/** Whoever looks over a shoulder sees the end of a number only. The server recorded the reading. */
export function HiddenPhone({ phone }: { phone: string }) {
  const { t } = useLanguage();
  const [isShown, setIsShown] = useState(false);
  return (
    <span className={styles.line}>
      <span aria-live="polite">
        {isShown ? formatPhone(phone) : t("staff.endsIn", { digits: phone.slice(-DIGITS_SHOWN) })}
      </span>
      <Button onClick={() => setIsShown((before) => !before)}>
        {t(isShown ? "staff.hideNumber" : "staff.showNumber")}
      </Button>
    </span>
  );
}
