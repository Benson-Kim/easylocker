import type { RefusalCode } from "./generated/refusals.gen";

export interface ApiFieldProblem {
  location: (string | number)[];
  kind: string;
  message: string;
}

export interface ApiProblem {
  /** False when the body did not come from the API, for example a gateway or captive portal page. */
  recognised: boolean;
  status: number;
  /** A newer server may say another word at runtime, so every choice needs an answer for the rest. */
  code: RefusalCode | "unrecognised_response";
  message: string;
  /** What the user can quote to support. Null when nothing quotable was received. */
  reference: string | null;
  fields: ApiFieldProblem[];
}

export interface FailedResponse {
  status: number;
  bodyText: string;
  /** Value of the X-Request-Id response header, used when the body carries no reference. */
  requestId?: string | null;
}

const UNSET_REFERENCE = "unknown";

export function parseProblem({ status, bodyText, requestId }: FailedResponse): ApiProblem {
  const detail = errorDetail(bodyText);
  if (!detail) {
    return {
      recognised: false,
      status,
      code: "unrecognised_response",
      message: "Something went wrong. Try again shortly.",
      reference: quotable(requestId),
      fields: [],
    };
  }
  return {
    recognised: true,
    status,
    code: detail.code as RefusalCode,
    message: detail.message,
    reference: quotable(detail.reference) ?? quotable(requestId),
    fields: Array.isArray(detail.fields) ? detail.fields.filter(isFieldProblem) : [],
  };
}

interface ReadableDetail {
  code: string;
  message: string;
  reference?: unknown;
  fields?: unknown;
}

function errorDetail(bodyText: string): ReadableDetail | null {
  const body = parseJson(bodyText);
  if (!isRecord(body) || !isRecord(body.error)) return null;
  const { code, message, reference, fields } = body.error;
  if (typeof code !== "string" || typeof message !== "string") return null;
  return { code, message, reference, fields };
}

function parseJson(text: string): unknown {
  try {
    return JSON.parse(text);
  } catch {
    return null;
  }
}

function quotable(reference: unknown): string | null {
  if (typeof reference !== "string") return null;
  const trimmed = reference.trim();
  return trimmed === "" || trimmed === UNSET_REFERENCE ? null : trimmed;
}

function isFieldProblem(value: unknown): value is ApiFieldProblem {
  return (
    isRecord(value) &&
    Array.isArray(value.location) &&
    value.location.every((part) => typeof part === "string" || typeof part === "number") &&
    typeof value.kind === "string" &&
    typeof value.message === "string"
  );
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}
