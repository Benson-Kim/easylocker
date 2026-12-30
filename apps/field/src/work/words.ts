/**
 * What a word of the server means here. The record of meanings has to name every word of the
 * contract, and no other. A word that a later server sends gets what is said for the unknown.
 */
export function meaningOf<Word extends string, Meaning>(
  meanings: Readonly<Record<Word, Meaning>>,
  said: Word | null | undefined,
  unknown: Meaning,
): Meaning {
  return typeof said === "string" && Object.hasOwn(meanings, said) ? meanings[said] : unknown;
}
