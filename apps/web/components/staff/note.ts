import { parseTrackingNumber } from "@easylocker/rules";

export type NoteProblem = "missing" | "short" | "secret";

const SHORTEST = 3;
const LONG_NUMBER = /\+?\d(?:[\s.()-]?\d){5,}/g;

/**
 * A reason is kept for good and shown to colleagues, so a code, a phone number or an id must not get
 * into one. A tracking number may stay: everyone who reads the reason can see it already.
 */
export function noteProblem(text: string): NoteProblem | null {
  const note = text.trim();
  if (note === "") return "missing";
  if (note.length < SHORTEST) return "short";
  const numbers = note.match(LONG_NUMBER) ?? [];
  return numbers.some((one) => parseTrackingNumber(one) === null) ? "secret" : null;
}
