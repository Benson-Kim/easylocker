/** Milliseconds since the epoch. Reading it never happens outside this module. */
export interface Clock {
  (): number;
  /** Told that a question goes out. What it returns wants the headers of the answer. */
  asking?: () => (answer: Headers) => void;
  /** Says when the time was put right, and not when it simply passed. */
  subscribe?: (onSet: () => void) => () => void;
}

export const systemClock: Clock = () => Date.now();
