"use client";

import { PhoneOutlined } from "@ant-design/icons";
import { Button } from "antd";
import { createContext, type ReactNode, useContext } from "react";

import { useLanguage } from "../lib/i18n/LanguageProvider";

const SupportPhoneContext = createContext<string | null>(null);

export function SupportPhoneProvider({
  phone,
  children,
}: {
  phone: string | null;
  children: ReactNode;
}) {
  return <SupportPhoneContext value={phone}>{children}</SupportPhoneContext>;
}

const DIALLABLE = /^\+?\d{3,15}$/;

/** Shown only when there is a number to call. */
export function CallSupport() {
  const { t } = useLanguage();
  const phone = useContext(SupportPhoneContext)?.replace(/\s/g, "") ?? "";
  if (!DIALLABLE.test(phone)) return null;
  return (
    <Button href={`tel:${phone}`} icon={<PhoneOutlined aria-hidden />}>
      {t("action.callSupport")}
    </Button>
  );
}
