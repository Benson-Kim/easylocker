import { requireInteger, requireString } from "./checks";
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
  for (const digit of drawn) requireInteger(digit, 0, 9);
  const body = drawn.join("");
  return `${body}${damm(body)}`;
}

export function parseTrackingNumber(text: string): string | null {
  requireString(text);
  const compact = cleanPasted(text).replace(/[ -]/g, "");
  return FORMAT.test(compact) && damm(compact) === 0 ? compact : null;
}

const BETWEEN_GROUPS = /^[ \r\n-]{1,3}$/;

/** The one tracking number in a pasted message. Null when there is none, or more than one. */
export function findTrackingNumber(text: string): string | null {
  requireString(text);
  const cleaned = cleanPasted(text);
  const groups = [...cleaned.matchAll(/[0-9]+/g)];
  const found = new Set<string>();
  groups.forEach((start, first) => {
    let digits = start[0];
    let end = start.index + digits.length;
    for (const group of groups.slice(first + 1)) {
      const isJoined = BETWEEN_GROUPS.test(cleaned.slice(end, group.index));
      if (digits.length > RANDOM_DIGITS || !isJoined) break;
      digits += group[0];
      end = group.index + group[0].length;
    }
    if (FORMAT.test(digits) && damm(digits) === 0) found.add(digits);
  });
  const [only = null] = found;
  return found.size === 1 ? only : null;
}
