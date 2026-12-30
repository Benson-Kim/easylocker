import type { RandomSource } from "./ports";

export interface RetryPolicy {
  readonly baseMs: number;
  readonly capMs: number;
  /** Retries in one run, however much progress is made between them. */
  readonly maxRetries: number;
}

function fraction(random: RandomSource): number {
  const [a = 0, b = 0, c = 0, d = 0] = random.bytes(4);
  return (a * 2 ** 24 + b * 2 ** 16 + c * 2 ** 8 + d) / 2 ** 32;
}

/** Full jitter: anything from zero to a ceiling that doubles with each failure in a row. */
export function retryDelayMs(
  policy: RetryPolicy,
  failuresInARow: number,
  random: RandomSource,
): number {
  const ceiling = Math.min(policy.capMs, policy.baseMs * 2 ** (failuresInARow - 1));
  return Math.floor(fraction(random) * ceiling);
}
