import { en, type MessageKey, type Messages } from "./en";
import { sw } from "./sw";

export const LANGUAGES = ["en", "sw"] as const;
export type Language = (typeof LANGUAGES)[number];

export type { MessageKey } from "./en";

type BaseOf<Key> = Key extends `${infer Base}.other` ? Base : never;
/** Message families that have a `.one` and a `.other` form. */
export type PluralKey = {
  [Base in BaseOf<MessageKey>]: `${Base}.one` extends MessageKey ? Base : never;
}[BaseOf<MessageKey>];

export type MessageParams = Record<string, string | number>;

const catalogues: Record<Language, Messages & Partial<Record<MessageKey, string>>> = {
  en: { ...en },
  sw: { ...sw },
};

/** Words that only some pages need, added by the page that needs them. */
export function addMessages(more: Record<Language, Partial<Record<MessageKey, string>>>): void {
  for (const language of LANGUAGES) Object.assign(catalogues[language], more[language]);
}

/** Whether there are words for a key that was put together from what the server said. */
export function hasMessage(key: string): key is MessageKey {
  return Object.hasOwn(catalogues.en, key);
}

export function isLanguage(value: unknown): value is Language {
  return LANGUAGES.some((language) => language === value);
}

export function otherLanguage(language: Language): Language {
  return language === "en" ? "sw" : "en";
}

export function fill(template: string, params: MessageParams): string {
  return template.replace(/\{(\w+)\}/g, (placeholder, name: string) =>
    Object.hasOwn(params, name) ? String(params[name]) : placeholder,
  );
}

export interface Translator {
  language: Language;
  t: (key: MessageKey, params?: MessageParams) => string;
  plural: (key: PluralKey, count: number, params?: MessageParams) => string;
}

export function createTranslator(language: Language): Translator {
  const messages = catalogues[language];
  const rules = new Intl.PluralRules(language);
  const t: Translator["t"] = (key, params = {}) => fill(messages[key] ?? key, params);
  return {
    language,
    t,
    plural: (key, count, params = {}) =>
      t(`${key}.${rules.select(count) === "one" ? "one" : "other"}`, { count, ...params }),
  };
}

const translators: Record<Language, Translator> = {
  en: createTranslator("en"),
  sw: createTranslator("sw"),
};

export function translatorFor(language: Language): Translator {
  return translators[language];
}
