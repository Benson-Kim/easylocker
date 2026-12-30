"use client";

import { createContext, type ReactNode, useContext, useEffect, useMemo, useState } from "react";

import { languageCookie } from "./languagePreference";
import { type Language, type Translator, translatorFor } from "./translate";

interface LanguageContextValue extends Translator {
  setLanguage: (language: Language) => void;
}

const LanguageContext = createContext<LanguageContextValue | null>(null);

export function LanguageProvider({
  initial,
  children,
}: {
  initial: Language;
  children: ReactNode;
}) {
  const [language, setLanguage] = useState(initial);
  useEffect(() => {
    document.documentElement.lang = language;
  }, [language]);
  const value = useMemo(
    () => ({
      ...translatorFor(language),
      setLanguage: (next: Language) => {
        document.cookie = languageCookie(next, window.location.protocol === "https:");
        setLanguage(next);
      },
    }),
    [language],
  );
  return <LanguageContext value={value}>{children}</LanguageContext>;
}

export function useLanguage(): LanguageContextValue {
  const value = useContext(LanguageContext);
  if (!value) throw new Error("useLanguage needs a LanguageProvider");
  return value;
}

/** Messages in the current language, or in the one a caller asks for. */
export function useMessages(language?: Language): Translator {
  const current = useLanguage();
  return language ? translatorFor(language) : current;
}
