import type { Language } from "../i18n/translate";

const NO_BREAK_SPACE = "\u00a0";

/** Text that is read as one thing, such as a date, never splits over two lines. */
export function unbroken(text: string): string {
  return text.replaceAll(" ", NO_BREAK_SPACE);
}

export interface Money {
  /** Whole minor units, as the API sends them. */
  minor: number;
  currency: string;
}

const MINOR_PER_MAJOR = 100;

export function formatMoney({ minor, currency }: Money): string {
  const isWhole = minor % MINOR_PER_MAJOR === 0;
  const amount = new Intl.NumberFormat("en-KE", {
    minimumFractionDigits: isWhole ? 0 : 2,
    maximumFractionDigits: 2,
  }).format(minor / MINOR_PER_MAJOR);
  return `${currency}${NO_BREAK_SPACE}${amount}`;
}

/** Thirteen digits read out as 4, 4 and 5. */
export function formatTrackingNumber(trackingNumber: string): string {
  const groups = /^(\d{4})(\d{4})(\d{5})$/.exec(trackingNumber);
  return groups ? groups.slice(1).join(NO_BREAK_SPACE) : trackingNumber;
}

export interface TimeFormat {
  time: (at: number) => string;
  date: (at: number) => string;
  isSameDay: (a: number, b: number) => boolean;
}

const locales: Record<Language, string> = { en: "en-GB", sw: "sw-KE" };

export function createTimeFormat(language: Language, timeZone: string): TimeFormat {
  const time = new Intl.DateTimeFormat("en-GB", {
    timeZone,
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  });
  const date = new Intl.DateTimeFormat(locales[language], {
    timeZone,
    day: "numeric",
    month: "long",
  });
  const day = new Intl.DateTimeFormat("en-CA", { timeZone, dateStyle: "short" });
  return {
    time: (at) => time.format(at),
    date: (at) => unbroken(date.format(at)),
    isSameDay: (a, b) => day.format(a) === day.format(b),
  };
}
