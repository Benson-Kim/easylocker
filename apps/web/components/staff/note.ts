import { hasLongNumber } from "../../lib/kept/longNumbers";

export type NoteProblem = "missing" | "short" | "secret";

const SHORTEST = 3;

/**
 * A reason is kept for good and shown to colleagues, so a code, a phone number or an id must not get
 * into one. A tracking number may stay: everyone who reads the reason can see it already.
 */
export function noteProblem(text: string): NoteProblem | null {
  const note = text.trim();
  if (note === "") return "missing";
  if (note.length < SHORTEST) return "short";
  return hasLongNumber(note) ? "secret" : null;
}
