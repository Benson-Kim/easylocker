const TEN = 10;

/** A slipped zero or point. It cannot be seen as wrong by its form, only beside the value before. */
export function isTenfold(before: number | null, next: number): boolean {
  if (before === null || before <= 0 || next <= 0) return false;
  return next >= before * TEN || next <= before / TEN;
}
