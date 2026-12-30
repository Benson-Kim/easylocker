"use client";

import { LockOutlined } from "@ant-design/icons";

import { ButtonLink } from "../../components/ButtonLink";
import { StateMessage } from "../../components/StateMessage";
import { useLanguage } from "../../lib/i18n/LanguageProvider";

/** A step inside a page that this person may read and not take. Nothing is asked for it. */
export function NoPart({ back }: { back: string }) {
  const { t } = useLanguage();
  return (
    <StateMessage
      Icon={LockOutlined}
      title={t("staff.noPart.title")}
      actions={
        <ButtonLink type="primary" href={back}>
          {t("staff.noPart.back")}
        </ButtonLink>
      }
    >
      <p>{t("staff.noPart.body")}</p>
    </StateMessage>
  );
}
