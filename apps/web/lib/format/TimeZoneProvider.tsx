"use client";

import { createContext, type ReactNode, useContext, useMemo } from "react";

import { useLanguage } from "../i18n/LanguageProvider";
import { createTimeFormat, type TimeFormat } from "./values";

const TimeZoneContext = createContext<string | null>(null);

/** Times show in the organisation's zone, not the device's, so two people read the same hour. */
export function TimeZoneProvider({
  timeZone,
  children,
}: {
  timeZone: string;
  children: ReactNode;
}) {
  return <TimeZoneContext value={timeZone}>{children}</TimeZoneContext>;
}

export function useTimeFormat(): TimeFormat {
  const timeZone = useContext(TimeZoneContext);
  if (!timeZone) throw new Error("useTimeFormat needs a TimeZoneProvider");
  const { language } = useLanguage();
  return useMemo(() => createTimeFormat(language, timeZone), [language, timeZone]);
}
