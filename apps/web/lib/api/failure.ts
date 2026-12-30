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
  "signedOut" | "noPermission" | "notFound" | "unreachable" | "tooMany" | "refused" | "broken";

/** How long somebody has to wait. Null when the server did not say. */
export interface Wait {
  until: number | null;
}

export interface LoadFailure {
  kind: FailureKind;
  reference: string | null;
  at: number;
  givenByRole: string | null;
  /** Set when one person asked for more than they may in some time. */
  wait: (Wait & { isAboutParcels: boolean }) | null;
}

const MANY_PARCELS = "too_many_parcels";

/** Said once somebody opened as many parcels as one person may. Null for any other failure. */
export function manyParcels(error: unknown): Wait | null {
  return error instanceof ApiFailure && error.problem.code === MANY_PARCELS
    ? { until: error.problem.retryAt }
    : null;
}

function kindOf({ problem, isRefusal }: ApiFailure): FailureKind {
  if (problem.code === "unreachable") return "unreachable";
  if (!isRefusal) return "broken";
  if (problem.status === 401) return "signedOut";
  if (problem.status === 403) return "noPermission";
  if (problem.status === 404) return "notFound";
  if (problem.status === 429) return "tooMany";
  return "refused";
}

export function describeFailure(error: unknown, now: number): LoadFailure {
  if (!(error instanceof ApiFailure)) {
    return { kind: "broken", reference: null, at: now, givenByRole: null, wait: null };
  }
  const { problem, at } = error;
  const kind = kindOf(error);
  return {
    kind,
    reference: problem.reference,
    at,
    givenByRole: problem.givenByRole,
    wait:
      kind === "tooMany"
        ? { until: problem.retryAt, isAboutParcels: problem.code === MANY_PARCELS }
        : null,
  };
}
