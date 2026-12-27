/** One line for where something is. What a name or an address already says is not said again. */
export function placeLine(...parts: readonly (string | null | undefined)[]): string {
  const said: string[] = [];
  const pieces = parts.flatMap((part) => part?.split(",").map((piece) => piece.trim()) ?? []);
  return pieces
    .filter((piece) => {
      const words = piece.toLowerCase();
      if (words === "") return false;
      const isSaid = said.some((one) => one === words || one.endsWith(` ${words}`));
      if (isSaid && /\p{L}/u.test(piece)) return false;
      said.push(words);
      return true;
    })
    .join(", ");
}
