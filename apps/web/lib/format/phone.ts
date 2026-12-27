import { normalisePhone } from "@easylocker/rules";

import { DEFAULT_COUNTRY } from "./defaults";
import { unbroken } from "./values";

const HOME = /^\+254(\d{3})(\d{3})(\d{3})$/;
/** Country codes have one, two or three digits, and only the first ones say how many. */
const ABROAD = /^\+(1|7|2[07]|3[0-469]|4[013-9]|5[1-8]|6[0-6]|8[1246]|9[0-58]|\d{3})(\d{4,12})$/;

const SEPARATORS = /[\s.()-]/g;

const complete = (text: string): string | null =>
  normalisePhone(text, DEFAULT_COUNTRY) ??
  (/^\+\d{8,15}$/.test(text.replace(SEPARATORS, "")) ? text.replace(SEPARATORS, "") : null);

function grouped(text: string): string {
  const number = complete(text);
  if (number === null) return text.trim();
  const home = HOME.exec(number);
  if (home) return `0${home[1]} ${home[2]} ${home[3]}`;
  const [, country = "", rest = ""] = ABROAD.exec(number) ?? [];
  if (country === "") return number;
  // Groups of three, with no digit left on its own at the end.
  const groups = rest.match(/\d{3}(?=\d{2})|\d+/g) ?? [];
  return `+${country} ${groups.join(" ")}`;
}

/**
 * One form for every number people read: `0700 000 412` for Kenya, and the international form in
 * groups for anywhere else. What is not a whole number is shown as it was typed.
 */
export function formatPhone(text: string): string {
  return complete(text) === null ? text.trim() : unbroken(grouped(text));
}

/** For a field: a number the server gave is shown as people write it, and typing is left alone. */
export function phoneInField(value: string): string {
  return normalisePhone(value, DEFAULT_COUNTRY) === value ? grouped(value) : value;
}
