export const REFERENCE_ALPHABET = "23456789ABCDEFGHJKMNPQRSTVWXYZ";

const REFERENCE = new RegExp(`^([${REFERENCE_ALPHABET}]{4})([${REFERENCE_ALPHABET}]{4})$`);
const NO_BREAK_SPACE = "\u00a0";

/** Two groups of four. Anything else, such as a gateway's own request id, is shown as it came. */
export function formatReference(code: string): string {
  const compact = code.replace(/[\s-]/g, "").toUpperCase();
  const groups = REFERENCE.exec(compact);
  return groups ? `${groups[1]}${NO_BREAK_SPACE}${groups[2]}` : code.trim();
}
