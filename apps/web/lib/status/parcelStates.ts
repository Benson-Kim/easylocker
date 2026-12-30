const ENDED: ReadonlySet<string> = new Set([
  "DELIVERED",
  "RETURNED",
  "CANCELLED",
  "LOST",
  "DAMAGED",
  "DISPOSED",
  "SEIZED",
]);

/** Nothing more happens to such a parcel, so nobody waits for an answer about it. */
export const hasEnded = (status: string) => ENDED.has(status);
