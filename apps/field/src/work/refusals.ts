/** What the buyer said, as whoever has the parcel heard it. */
export const REFUSAL_WORDS = ["ordered", "never", "mind", "cost", "damaged", "none"] as const;
export type RefusalWords = (typeof REFUSAL_WORDS)[number];

/** In front of the rider, or on the phone. A record without either is looked at by a person. */
export type HowRefused = "MET" | "PHONED";

/** As the server names them. An earlier one has no word for a buyer who gave no reason. */
export const REFUSED_AS = {
  ordered: "NOT_ORDERED",
  never: "NOT_ORDERED",
  damaged: "DAMAGED",
  mind: "CHANGED_MIND",
  cost: "CHANGED_MIND",
  none: "NOT_SAID",
} as const satisfies Record<RefusalWords, string>;

export function inEarlierWords(said: RefusalWords) {
  const reason = REFUSED_AS[said];
  return reason === "NOT_SAID" ? "CHANGED_MIND" : reason;
}
