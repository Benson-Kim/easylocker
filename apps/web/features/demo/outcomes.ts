import { ApiFailure } from "../../lib/api/failure";
import { type Problem, unreachable } from "../../lib/api/problem";
import { DEMO_NOW, SAMPLE_ERROR_REFERENCE } from "./sampleData";

/** An answer that never comes. */
export const never = new Promise<never>(() => undefined);

export function refusal(status: number, code: string, more: Partial<Problem> = {}): ApiFailure {
  return new ApiFailure(
    {
      ...unreachable(),
      recognised: true,
      status,
      code,
      reference: SAMPLE_ERROR_REFERENCE,
      ...more,
    },
    DEMO_NOW,
  );
}

export const noAnswer = () => new ApiFailure(unreachable(), DEMO_NOW);

export const noPermission = () =>
  refusal(403, "missing_permission", { givenByRole: "seller_admin" });

/** What a screen's state means for its first read. Any other state gets the value. */
export function answerFor<Value>(state: string, value: Value): Promise<Value> {
  switch (state) {
    case "loading":
      return never;
    case "error":
      return Promise.reject(refusal(503, "unavailable"));
    case "noPermission":
      return Promise.reject(noPermission());
    case "manyParcels":
      return Promise.reject(refusal(429, "too_many_parcels", { retryAt: DEMO_NOW + 25 * 60_000 }));
    case "unreachable":
      return Promise.reject(noAnswer());
    default:
      return Promise.resolve(value);
  }
}
