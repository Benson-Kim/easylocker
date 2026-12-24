"use client";

import { CompassOutlined } from "@ant-design/icons";

import { StateMessage } from "../../components/StateMessage";
import { useLanguage } from "../../lib/i18n/LanguageProvider";

export function NotFound() {
  const { t } = useLanguage();
  return (
    <main>
      <StateMessage Icon={CompassOutlined} title={t("error.notFound.title")}>
        <p>{t("error.notFound.body")}</p>
      </StateMessage>
    </main>
  );
}
