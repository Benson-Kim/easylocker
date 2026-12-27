"use client";

import { CheckCircleFilled, MinusCircleOutlined } from "@ant-design/icons";

import { ToneTag } from "../../components/staff/ToneTag";
import { useLanguage } from "../../lib/i18n/LanguageProvider";

export function UsedTag({ isUsed }: { isUsed: boolean }) {
  const { t } = useLanguage();
  return isUsed ? (
    <ToneTag tone="done" Icon={CheckCircleFilled}>
      {t("settings.used")}
    </ToneTag>
  ) : (
    <ToneTag tone="neutral" Icon={MinusCircleOutlined}>
      {t("settings.unused")}
    </ToneTag>
  );
}
