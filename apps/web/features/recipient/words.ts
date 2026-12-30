import { DEFAULT_TIME_ZONE } from "../../lib/format/defaults";
import { startOfDay } from "../../lib/format/days";
import { isAllDay, type Span } from "../../lib/format/openingHours";
import { createTimeFormat, formatMoney, type Money } from "../../lib/format/values";
import { fill, type Language, type MessageParams, translatorFor } from "../../lib/i18n/translate";
import { type Contact, sampleContact } from "./contact";
import { messagesEn, type RecipientKey } from "./messages.en";
import { messagesSw } from "./messages.sw";

const NO_BREAK_SPACE = "\u00a0";
/** `[call us|ask the seller]`: what is said with a number to call, and without one. */
const WITH_OR_WITHOUT_A_CALL = /\[([^|\]]*)\|([^\]]*)\]/g;
const catalogues: Record<Language, Readonly<Record<RecipientKey, string>>> = {
  en: messagesEn,
  sw: messagesSw,
};
const locales: Record<Language, string> = { en: "en-GB", sw: "sw-KE" };

type PluralBase<Key> = Key extends `${infer Base}.other` ? Base : never;
export type CountKey = {
  [Base in PluralBase<RecipientKey>]: `${Base}.one` extends RecipientKey ? Base : never;
}[PluralBase<RecipientKey>];

export interface Run {
  text: string;
  isStrong: boolean;
}

/** A seller or goods that may not be named yet are null, and are then called what they are. */
export type Said = Readonly<Record<string, string | number | null>>;

export interface Words {
  language: Language;
  appName: string;
  contact: Contact;
  t: (key: RecipientKey, params?: Said) => string;
  count: (key: CountKey, count: number, params?: Said) => string;
  /** A message cut where `**` stands, before anything from the server is put in. */
  runs: (key: RecipientKey, params?: Said) => readonly Run[];
  /** `14:06`, with the part of the day in Swahili. */
  time: (at: number) => string;
  /** The hour of a shop, from `08:00`. */
  hour: (clock: string) => string;
  /** Every time it is open on one day. Nothing for a day that is closed. */
  hours: (hours: readonly Span[]) => string;
  /** `Friday 2 January` */
  day: (at: number) => string;
  weekday: (at: number) => string;
  /** `Friday 2 January, 18:00` */
  moment: (at: number) => string;
  /** Only the time when it was today. */
  recent: (at: number, now: number) => string;
  money: (money: Money) => string;
  isSameDay: (a: number, b: number) => boolean;
}

const spoken = (hour: number) =>
  hour < 5 || hour >= 20
    ? "dayPart.night"
    : hour < 12
      ? "dayPart.morning"
      : hour < 16
        ? "dayPart.afternoon"
        : "dayPart.evening";

export function createWords(language: Language, contact: Contact = sampleContact): Words {
  const { menu, call } = contact;
  const messages = catalogues[language];
  /** Said on every page that would send people to the menu, while there is none. */
  const saying = (key: RecipientKey): string => {
    const instead = `${key}.noMenu`;
    const text =
      menu === null && instead in messages ? messages[instead as RecipientKey] : messages[key];
    return text.replace(WITH_OR_WITHOUT_A_CALL, call ? "$1" : "$2");
  };
  const unnamed = (text: string, params: Said): MessageParams => {
    const isFirst = (name: string) => new RegExp(`(?:^|[.?!] )\\{${name}\\}`).test(text);
    const said = (name: string, value: string | number | null) => {
      if (value !== null) return value;
      const words = messages[name === "contents" ? "names.goods" : "names.seller"];
      return isFirst(name) ? words.charAt(0).toUpperCase() + words.slice(1) : words;
    };
    return Object.fromEntries(
      Object.entries(params).map(([name, value]) => [name, said(name, value)]),
    );
  };
  const always: MessageParams = menu === null ? {} : { menu };
  const timeZone = DEFAULT_TIME_ZONE;
  const format = createTimeFormat(language, timeZone);
  const plurals = new Intl.PluralRules(language);
  const weekdays = new Intl.DateTimeFormat(locales[language], { timeZone, weekday: "long" });
  const t: Words["t"] = (key, params) => {
    const text = saying(key);
    return fill(text, { ...always, ...unnamed(text, params ?? {}) });
  };
  const inWords = (clock: string) =>
    t(spoken(Number(clock.slice(0, 2))), { time: clock }).replace(" ", NO_BREAK_SPACE);
  const time = (at: number) => inWords(format.time(at));
  // Written as a number, the end of a day reads like the start of one.
  const hour = (clock: string) =>
    clock.startsWith("00:00") ? t("midnight") : inWords(clock).replace(/^0(?=\d)/, "");
  const day = (at: number) => `${weekdays.format(at)} ${format.date(at)}`;
  const moment = (at: number) => t("moment", { day: day(at), time: time(at) });
  return {
    language,
    contact,
    appName: translatorFor(language).t("app.name"),
    t,
    count: (key, count, params) =>
      t(`${key}.${plurals.select(count) === "one" ? "one" : "other"}`, { count, ...params }),
    runs: (key, params) => {
      const whole = saying(key);
      const said = { ...always, ...unnamed(whole.replaceAll("**", ""), params ?? {}) };
      return whole
        .split("**")
        .map((part, index) => ({
          text: fill(part, said),
          isStrong: index % 2 === 1,
        }))
        .filter(({ text }) => text !== "");
    },
    time,
    hour,
    hours: (spans) =>
      spans
        .map((span) =>
          isAllDay(span)
            ? t("allDay")
            : t("hours", { opens: hour(span.opens), closes: hour(span.closes) }),
        )
        .join(", "),
    day,
    weekday: (at) => weekdays.format(at),
    moment,
    recent: (at, now) => (format.isSameDay(at, now) ? time(at) : moment(at)),
    money: formatMoney,
    isSameDay: format.isSameDay,
  };
}

const made = new WeakMap<Contact, Partial<Record<Language, Words>>>();

export function wordsIn(language: Language, contact: Contact = sampleContact): Words {
  const before = made.get(contact) ?? {};
  const words = before[language] ?? createWords(language, contact);
  made.set(contact, { ...before, [language]: words });
  return words;
}

/** Noon of a day such as `2026-01-01`, which is that day in every way of writing it. */
export function noonOf(date: string): number {
  return (startOfDay(date, DEFAULT_TIME_ZONE) ?? Number.NaN) + 12 * 60 * 60_000;
}

/** `2026-01-01` and `14:06` as the clocks in Kenya show them. */
export function localClock(at: number): { date: string; time: string } {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: DEFAULT_TIME_ZONE,
    dateStyle: "short",
  }).format(at);
  return { date: parts, time: createTimeFormat("en", DEFAULT_TIME_ZONE).time(at) };
}

const GROUPS = /^(\d{4})(\d{4})(\d{5})$/;

/** The last five digits stand out, because they are enough at a counter. */
export function parcelDigits(number: string): { start: string; end: string; whole: string } {
  const [, first = "", second = "", end = number] = GROUPS.exec(number) ?? [];
  const start = [first, second].filter(Boolean).join(NO_BREAK_SPACE);
  return { start, end, whole: [start, end].filter(Boolean).join(NO_BREAK_SPACE) };
}

export const unbroken = (text: string) => text.replaceAll(" ", NO_BREAK_SPACE);

/** The names our messages come from, in one sentence. Null while they are not known. */
export function senderNames({ t, contact }: Words, joint: "and" | "or"): string | null {
  return contact.senders.length === 0
    ? null
    : contact.senders.reduce((one, two) => t(joint, { one, two }));
}
