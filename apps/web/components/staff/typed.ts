import { DEFAULT_CURRENCY } from "../../lib/format/defaults";
import type { Money } from "../../lib/format/values";

/** An amount as people type it, or null when it is not one. */
export function amountFrom(text: string, currency: string = DEFAULT_CURRENCY): Money | null {
  const plain = text.trim().replace(/,(?=\d{3}(?:\D|$))/g, "");
  if (!/^\d{1,10}(?:\.\d{1,2})?$/.test(plain)) return null;
  return { minor: Math.round(Number(plain) * 100), currency };
}

export function wholeFrom(text: string, least: number, most: number): number | null {
  const plain = text.trim().replace(/[\s,]/g, "");
  if (!/^\d{1,10}$/.test(plain)) return null;
  const value = Number(plain);
  return value >= least && value <= most ? value : null;
}
