"use client";

import { ToolOutlined } from "@ant-design/icons";

import { StateMessage } from "../../components/StateMessage";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import type { MessageKey } from "../../lib/i18n/translate";

export function NotBuilt({ page }: { page: MessageKey }) {
  const { t } = useLanguage();
  return (
    <StateMessage Icon={ToolOutlined} title={t("demo.notBuilt.title", { page: t(page) })}>
      <p>{t("demo.notBuilt.body")}</p>
    </StateMessage>
  );
}
