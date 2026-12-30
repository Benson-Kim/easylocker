/** The most the server takes of each, in characters. */
export const LONGEST = {
  recipientName: 120,
  organisationName: 200,
  address: 500,
  landmark: 200,
  contents: 200,
  note: 500,
} as const;

/** How many characters are too many, counted as the server counts them: one for an emoji. */
export function excess(text: string, longest: number): number {
  return Math.max(0, [...text.trim()].length - longest);
}

export const isTooLong = (text: string, longest: number) => excess(text, longest) > 0;
