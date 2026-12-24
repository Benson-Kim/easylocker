"use client";

import { ConfigProvider } from "antd";
import type { ReactNode } from "react";

import { antLocales } from "../lib/i18n/antLocales";
import { useLanguage } from "../lib/i18n/LanguageProvider";
import { antConfig, antTheme, antThemeWide } from "./antTheme";
import { StyleRegistry } from "./StyleRegistry";
import { useIsWide } from "./useIsWide";

export function ThemeProvider({
  nonce,
  children,
}: {
  nonce: string | undefined;
  children: ReactNode;
}) {
  const { language } = useLanguage();
  const isWide = useIsWide();
  return (
    <StyleRegistry nonce={nonce}>
      <ConfigProvider
        {...antConfig}
        theme={isWide ? antThemeWide : antTheme}
        locale={antLocales[language]}
        {...(nonce ? { csp: { nonce } } : {})}
      >
        {children}
      </ConfigProvider>
    </StyleRegistry>
  );
}
