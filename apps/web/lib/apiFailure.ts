import type { ApiProblem } from "@easylocker/contracts";

/** What a port throws when the API answers with an error or cannot be reached. */
export class ApiFailure extends Error {
  override readonly name = "ApiFailure";

  constructor(
    readonly problem: ApiProblem,
    readonly at: number,
  ) {
    super(problem.code);
  }
}

export interface LoadFailure {
  reference: string | null;
  at: number;
}

export function describeFailure(error: unknown, now: number): LoadFailure {
  return error instanceof ApiFailure
    ? { reference: error.problem.reference, at: error.at }
    : { reference: null, at: now };
}
