import type { Words } from "../../components/staff/words";

/** What a place can lack, in the server's words and in ours. */
const known = {
  "active contract": "place.missing.contract",
  "current compliance records": "place.missing.compliance",
  "opening hours": "place.missing.hours",
  "point terms": "place.missing.terms",
} as const;
export type KnownMissing = keyof typeof known;

export function missingWords(missing: readonly string[], { t }: Pick<Words, "t">): string {
  return missing
    .map((one) => (Object.hasOwn(known, one) ? t(known[one as KnownMissing]) : one))
    .join(", ");
}

/** The server says what is missing only inside a sentence for people. */
export function missingIn(message: string): KnownMissing[] {
  return (Object.keys(known) as KnownMissing[]).filter((one) => message.includes(one));
}
