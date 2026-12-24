import { InvalidRuleInputError } from "./errors";
import { cleanPasted } from "./text";

export const RANDOM_DIGITS = 12;

const FORMAT = new RegExp(`^[0-9]{${RANDOM_DIGITS + 1}}$`);

const DAMM = [
  "0317598642",
  "7092154863",
  "4206871359",
  "1750983426",
  "6123045978",
  "3674209581",
  "5869720134",
  "8945362017",
  "9438617205",
  "2581436790",
] as const;

function damm(digits: string): number {
  return [...digits].reduce((state, digit) => Number(DAMM[state]?.[Number(digit)]), 0);
}

/** `randomBelow(n)` must return a cryptographically random integer in [0, n). */
export function generateTrackingNumber(randomBelow: (limit: number) => number): string {
  const drawn = Array.from({ length: RANDOM_DIGITS }, () => randomBelow(10));
  if (!drawn.every((digit) => Number.isInteger(digit) && digit >= 0 && digit <= 9)) {
    throw new InvalidRuleInputError("the random source returned a value outside its range");
  }
  const body = drawn.join("");
  return `${body}${damm(body)}`;
}

export function parseTrackingNumber(text: string): string | null {
  const compact = cleanPasted(text).replace(/[ -]/g, "");
  return FORMAT.test(compact) && damm(compact) === 0 ? compact : null;
}
