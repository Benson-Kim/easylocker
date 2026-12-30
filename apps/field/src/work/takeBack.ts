/** As long as the buyer can still be at the counter. After it the server takes no such record. */
export const TAKE_BACK_MS = 30 * 60_000;

/** A clock that was moved back is no reason to refuse someone who stands there. */
export const mayTakeBack = (handedOverAtMs: number, nowMs: number) =>
  nowMs - handedOverAtMs <= TAKE_BACK_MS;
