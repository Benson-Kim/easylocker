import type { Money } from "./values";

const DECIMAL = /^(\d{1,10})(?:\.(\d{1,2}))?$/;

function minorOf(text: string): number | null {
  const parts = DECIMAL.exec(text);
  if (!parts) return null;
  return Number(parts[1]) * 100 + Number((parts[2] ?? "").padEnd(2, "0"));
}

/** Reads the API's exact decimal without going through a fraction. */
export function moneyFromApi(amount: string, currency: string): Money {
  const minor = minorOf(amount);
  if (minor === null) throw new Error("The server sent an amount this page cannot read");
  return { minor, currency };
}

/** What a person types, such as `1,500` or `1500.50`, as the API's decimal. Null when unreadable. */
export function typedAmount(text: string): string | null {
  const compact = text.replace(/[\s,]/g, "");
  return minorOf(compact) === null ? null : compact;
}

const THOUSANDS = /^[1-9]\d{0,2},\d{3}$/;

/** `30`, `30.5` or `30,5` in units of a thousandth or a tenth, as the whole number the API takes. */
export function typedMeasure(text: string, unitsPerOne: number): number | null {
  // `1,000` is a thousand to one person and one to another, so it is asked again.
  if (THOUSANDS.test(text.trim())) return null;
  const compact = text.trim().replace(",", ".");
  if (!/^\d{1,5}(?:\.\d{1,3})?$/.test(compact)) return null;
  const units = Number(compact) * unitsPerOne;
  const whole = Math.round(units);
  return whole > 0 && Math.abs(units - whole) < 1e-6 ? whole : null;
}
