/** Milliseconds since the epoch. Reading it never happens outside this module. */
export type Clock = () => number;

export const systemClock: Clock = () => Date.now();
