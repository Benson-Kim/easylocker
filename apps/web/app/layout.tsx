import "@fontsource/atkinson-hyperlegible/400.css";
import "@fontsource/atkinson-hyperlegible/700.css";
import "./globals.css";

import type { Metadata, Viewport } from "next";
import { cookies, headers } from "next/headers";
import type { ReactNode } from "react";

import { ServerClock } from "../lib/clock/ClockProvider";
import { systemClock } from "../lib/clock/system";
import { DEFAULT_TIME_ZONE } from "../lib/format/defaults";
import { TimeZoneProvider } from "../lib/format/TimeZoneProvider";
import { LanguageProvider } from "../lib/i18n/LanguageProvider";
import { LANGUAGE_COOKIE, languageFrom } from "../lib/i18n/languagePreference";
import { translatorFor } from "../lib/i18n/translate";
import { NONCE_HEADER } from "../lib/security/headers";
import { cssVariables } from "../theme/cssVariables";
import { ThemeProvider } from "../theme/ThemeProvider";
import { color } from "../theme/tokens";

export const metadata: Metadata = { title: translatorFor("en").t("app.name") };
export const viewport: Viewport = { themeColor: color.ink };

export default async function RootLayout({ children }: { children: ReactNode }) {
  const nonce = (await headers()).get(NONCE_HEADER) ?? undefined;
  const language = languageFrom((await cookies()).get(LANGUAGE_COOKIE)?.value);
  return (
    <html lang={language}>
      <head>
        <style
          nonce={nonce}
          suppressHydrationWarning
          dangerouslySetInnerHTML={{ __html: cssVariables }}
        />
      </head>
      <body>
        <LanguageProvider initial={language}>
          <ThemeProvider nonce={nonce}>
            <TimeZoneProvider timeZone={DEFAULT_TIME_ZONE}>
              <ServerClock drawnAt={systemClock()}>{children}</ServerClock>
            </TimeZoneProvider>
          </ThemeProvider>
        </LanguageProvider>
      </body>
    </html>
  );
}
