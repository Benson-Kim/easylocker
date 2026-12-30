import { isLanguage, type Language } from "./translate";

export const LANGUAGE_COOKIE = "language";
const ONE_YEAR_SECONDS = 365 * 24 * 60 * 60;

export function languageFrom(value: string | undefined): Language {
  return isLanguage(value) ? value : "en";
}

export function languageCookie(language: Language, secure: boolean): string {
  const attributes = ["Path=/", `Max-Age=${ONE_YEAR_SECONDS}`, "SameSite=Lax"];
  if (secure) attributes.push("Secure");
  return [`${LANGUAGE_COOKIE}=${language}`, ...attributes].join("; ");
}
