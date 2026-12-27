import { createContext, useContext, useMemo } from "react";

import { type MessageKey, messages } from "./messages";
import { shopWords } from "./shopWords";

export type Language = "en" | "sw";

type Names<Text extends string> = Text extends `${string}{${infer Name}}${infer Rest}`
  ? Name | Names<Rest>
  : never;

type English<Key extends MessageKey> = (typeof messages)[Key]["en"];
export type Values<Key extends MessageKey> = Readonly<Record<Names<English<Key>>, string | number>>;

/** A message that names values cannot be used without them. */
export type Args<Key extends MessageKey> = [Names<English<Key>>] extends [never]
  ? []
  : [values: Values<Key>];

/** Messages that need no values. */
export type PlainKey = {
  [Key in MessageKey]: [Names<English<Key>>] extends [never] ? Key : never;
}[MessageKey];

export interface Translate {
  <Key extends MessageKey>(key: Key, ...values: Args<Key>): string;
}

/** Pages that riders and shops share say some things in other words behind a counter. */
export type Role = "RIDER" | "SHOP";

export function translator(language: Language, role: Role = "RIDER"): Translate {
  const own: typeof shopWords | null = role === "SHOP" ? shopWords : null;
  return (key, ...[values]) =>
    (own?.[key] ?? messages[key])[language].replace(/\{(\w+)\}/g, (_, name: string) =>
      String((values as Record<string, string | number> | undefined)?.[name] ?? ""),
    );
}

type Counted<Key> = Key extends `${infer Base}.one` ? Base : never;
export type CountedKey = Counted<MessageKey>;

/** `x.one` for one and `x.other` for every other number, in both languages. */
export function counted(t: Translate, key: CountedKey, n: number, more: object = {}): string {
  const full = `${key}.${n === 1 ? "one" : "other"}` as MessageKey;
  return (t as (key: MessageKey, values: object) => string)(full, { n, ...more });
}

export const LanguageContext = createContext<Language>("en");

export const RoleContext = createContext<Role>("RIDER");

export function useText() {
  const language = useContext(LanguageContext);
  const role = useContext(RoleContext);
  return useMemo(() => {
    const t = translator(language, role);
    const count = (key: CountedKey, n: number, more?: object) => counted(t, key, n, more);
    return { t, count, language, times: timesIn(language) };
  }, [language, role]);
}

const ZONE = "Africa/Nairobi";
const NAIROBI_MS = 3 * 3_600_000;
const DAY_MS = 86_400_000;
const MONTHS = {
  en: "January February March April May June July August September October November December",
  sw: "Januari Februari Machi Aprili Mei Juni Julai Agosti Septemba Oktoba Novemba Desemba",
};

const inNairobi = (ms: number) => new Date(ms + NAIROBI_MS);
const pad = (value: number) => String(value).padStart(2, "0");
const dayOf = (ms: number) => Math.floor((ms + NAIROBI_MS) / DAY_MS);

/** Times are Kenya's, whatever zone the phone is set to. Kenya has no summer time. */
export function timesIn(language: Language) {
  const t = translator(language);
  const clock = (ms: number) => {
    const at = inNairobi(ms);
    return `${pad(at.getUTCHours())}:${pad(at.getUTCMinutes())}`;
  };
  const date = (ms: number) => {
    const at = inNairobi(ms);
    return `${at.getUTCDate()} ${MONTHS[language].split(" ")[at.getUTCMonth()] ?? ""}`;
  };
  return {
    zone: ZONE,
    clock,
    date,
    /** The day is said as soon as it is not today, so midnight never makes a time ambiguous. */
    said: (ms: number, nowMs: number) => {
      const days = dayOf(nowMs) - dayOf(ms);
      if (days === 0) return clock(ms);
      if (days === 1) return t("time.yesterday", { time: clock(ms) });
      return `${date(ms)}, ${clock(ms)}`;
    },
    length: (ms: number) => {
      const minutes = Math.max(0, Math.floor(ms / 60_000));
      const [h, m] = [Math.floor(minutes / 60), minutes % 60];
      if (h === 0) return t("time.minutes", { m });
      return m === 0 ? t("time.wholeHours", { h }) : t("time.hours", { h, m });
    },
  };
}
