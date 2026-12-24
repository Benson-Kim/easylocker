import type { Problem } from "./problem";

/** What a port throws when the API answers with an error or cannot be reached. */
export class ApiFailure extends Error {
  override readonly name = "ApiFailure";

  constructor(
    readonly problem: Problem,
    readonly at: number,
  ) {
    super(problem.code);
  }

  /**
   * True when the server answered and changed nothing. Otherwise a write may have gone through,
   * and repeating it is safe only with the same idempotency key.
   */
  get isRefusal(): boolean {
    const { recognised, status } = this.problem;
    return recognised && status >= 400 && status < 500;
  }
}

export type FailureKind =
  "signedOut" | "noPermission" | "notFound" | "unreachable" | "refused" | "broken";

export interface LoadFailure {
  kind: FailureKind;
  reference: string | null;
  at: number;
  givenByRole: string | null;
}

function kindOf({ problem, isRefusal }: ApiFailure): FailureKind {
  if (problem.code === "unreachable") return "unreachable";
  if (!isRefusal) return "broken";
  if (problem.status === 401) return "signedOut";
  if (problem.status === 403) return "noPermission";
  if (problem.status === 404) return "notFound";
  return "refused";
}

export function describeFailure(error: unknown, now: number): LoadFailure {
  if (!(error instanceof ApiFailure)) {
    return { kind: "broken", reference: null, at: now, givenByRole: null };
  }
  const { problem, at } = error;
  return {
    kind: kindOf(error),
    reference: problem.reference,
    at,
    givenByRole: problem.givenByRole,
  };
}
