"use client";

import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { HiddenPhone } from "../HiddenPhone";

const DIGITS_SHOWN = 3;

/** The number of one of our own people. Its end tells two of one name apart and opens nothing. */
export function ColleaguePhone({ phone }: { phone: string }) {
  const { t } = useLanguage();
  return (
    <HiddenPhone
      phone={phone}
      instead={t("staff.endsIn", { digits: phone.slice(-DIGITS_SHOWN) })}
    />
  );
}
