"use client";

import { ToolOutlined } from "@ant-design/icons";

import { StateMessage } from "../../components/StateMessage";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { type PageId, pages } from "../../lib/navigation/entries";
import { Permitted } from "./Permitted";

/** A page of the menu that has no screen yet. */
export function OtherPage({ page }: { page: PageId }) {
  const { t } = useLanguage();
  return (
    <Permitted page={page}>
      <StateMessage Icon={ToolOutlined} title={t("notReady.title", { page: t(pages[page].label) })}>
        <p>{t("notReady.body")}</p>
      </StateMessage>
    </Permitted>
  );
}
