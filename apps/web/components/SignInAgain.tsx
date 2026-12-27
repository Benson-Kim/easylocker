"use client";

import { LoginOutlined } from "@ant-design/icons";

import { useLanguage } from "../lib/i18n/LanguageProvider";
import { ButtonLink } from "./ButtonLink";
import { Notice } from "./Notice";

/** The server wants a newer sign-in before a change that matters. Nothing was changed yet. */
export function SignInAgain({ body, href }: { body: string; href: string }) {
  const { t } = useLanguage();
  return (
    <Notice
      tone="attention"
      Icon={LoginOutlined}
      title={t("till.signIn.title")}
      body={body}
      action={
        <ButtonLink type="primary" href={href}>
          {t("till.signIn.open")}
        </ButtonLink>
      }
    />
  );
}
