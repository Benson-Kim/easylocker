import { type ApiProblem, type Clash, parseProblem } from "@easylocker/contracts";

import type { ProxyRefusal } from "../bff/answers";

/** What the server, our own proxy or this browser says. */
export type ProblemCode = ApiProblem["code"] | ProxyRefusal | "unreachable";

/** The API's error body, with everything a screen may need to explain it. */
export interface Problem extends Omit<ApiProblem, "code"> {
  code: ProblemCode;
  /** The record as it is now. Sent with `stale_version`. */
  clash: Clash | null;
  details: Readonly<Record<string, unknown>>;
  /** Sent with `missing_permission`. */
  givenByRole: string | null;
  /** When it makes sense to try again, in epoch milliseconds. */
  retryAt: number | null;
}

export interface FailedAnswer {
  status: number;
  bodyText: string;
  headers: Headers;
  now: number;
}

/** The person opened another organisation, in another tab for one. Nothing was looked at. */
export const ORGANISATION_CHANGED = "organisation_changed" satisfies ProblemCode;
/** Names the organisation the page shows, so nothing is done for another one. */
export const EXPECTED_ORGANISATION = "X-Expected-Organisation";

const SECOND = 1000;

/** The one place an error answer is read. It never throws. */
export function readProblem({ status, bodyText, headers, now }: FailedAnswer): Problem {
  const problem = parseProblem({ status, bodyText, requestId: headers.get("X-Request-Id") });
  const error = problem.recognised ? errorOf(bodyText) : {};
  const wait = Number(headers.get("Retry-After") ?? Number.NaN);
  return {
    ...problem,
    clash: isClash(error.clash) ? error.clash : null,
    details: isRecord(error.details) ? error.details : {},
    givenByRole: typeof error.given_by_role === "string" ? error.given_by_role : null,
    retryAt: Number.isFinite(wait) ? now + wait * SECOND : null,
  };
}

/** Nothing came back at all: no network, or no answer in time. */
export function unreachable(): Problem {
  return {
    recognised: false,
    status: 0,
    code: "unreachable",
    message: "",
    reference: null,
    fields: [],
    clash: null,
    details: {},
    givenByRole: null,
    retryAt: null,
  };
}

function errorOf(bodyText: string): Record<string, unknown> {
  const body: unknown = JSON.parse(bodyText);
  return isRecord(body) && isRecord(body.error) ? body.error : {};
}

function isClash(value: unknown): value is Clash {
  return isRecord(value) && typeof value.version === "number" && isRecord(value.values);
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}
