"use client";

import { LockOutlined, SwapOutlined } from "@ant-design/icons";
import { Button } from "antd";

import { ButtonLink } from "../../components/ButtonLink";
import { StateMessage } from "../../components/StateMessage";
import { useLanguage } from "../../lib/i18n/LanguageProvider";
import { type PageId, pages } from "../../lib/navigation/entries";
import { useChangeOrganisation } from "./ChangeOrganisationContext";

export interface NoPermissionProps {
  page: PageId;
  organisationName: string;
  /** Somewhere the person can go. Null when they can open nothing. */
  goTo: PageId | null;
}

export function NoPermission({ page, organisationName, goTo }: NoPermissionProps) {
  const { t } = useLanguage();
  const changeOrganisation = useChangeOrganisation();
  const pageName = t(pages[page].label);
  return (
    <StateMessage
      Icon={LockOutlined}
      title={t("noPermission.title", { page: pageName })}
      actions={
        <>
          {goTo ? (
            <ButtonLink type="primary" href={pages[goTo].path}>
              {t("noPermission.go", { page: t(pages[goTo].label) })}
            </ButtonLink>
          ) : null}
          {changeOrganisation ? (
            <Button icon={<SwapOutlined aria-hidden />} onClick={changeOrganisation}>
              {t("organisation.change")}
            </Button>
          ) : null}
        </>
      }
    >
      <p>{t("noPermission.body", { organisation: organisationName, page: pageName })}</p>
    </StateMessage>
  );
}
