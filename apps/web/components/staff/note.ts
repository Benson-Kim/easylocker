import { hasLongNumber } from "../../lib/kept/longNumbers";

export type NoteProblem = "missing" | "short" | "secret";

/** What the server takes for most decisions. */
export const SHORTEST_NOTE = 3;

/**
 * A reason is kept for good and shown to colleagues, so a code, a phone number or an id must not get
 * into one. A tracking number may stay: everyone who reads the reason can see it already.
 */
export function noteProblem(text: string, shortest = SHORTEST_NOTE): NoteProblem | null {
  const note = text.trim();
  if (note === "") return "missing";
  if (note.length < shortest) return "short";
  return hasLongNumber(note) ? "secret" : null;
}
