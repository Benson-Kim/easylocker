import { ApiFailure } from "./failure";
import { ORGANISATION_CHANGED } from "./problem";

/** One thing the person asked for. Its key makes sending it twice do it once. */
export interface Intent {
  key: string;
  /** What was asked, so that a changed request never travels under an old key. */
  request: string;
}

export type NewKey = () => string;

export const newIdempotencyKey: NewKey = () => crypto.randomUUID();

/** Keeps the key while the same request is repeated, and makes a new one for anything else. */
export function intentFor(current: Intent | null, input: unknown, newKey: NewKey): Intent {
  const request = JSON.stringify(input ?? null);
  return current?.request === request ? current : { key: newKey(), request };
}

/**
 * After an answer the key is spent. Without one the write may have happened, so it is kept, and
 * so is the key of a request that nobody looked at because another organisation was open.
 */
export function intentAfter(intent: Intent, error: unknown): Intent | null {
  if (!(error instanceof ApiFailure)) return null;
  return !error.isRefusal || error.problem.code === ORGANISATION_CHANGED ? intent : null;
}
