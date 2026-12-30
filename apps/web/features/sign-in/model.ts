import type { ProblemCode } from "../../lib/api/problem";
import { normalisePhone } from "@easylocker/rules";

import type { MutationFailure, MutationState } from "../../lib/api/useMutation";
import { DEFAULT_COUNTRY } from "../../lib/format/defaults";
import type { MessageKey } from "../../lib/i18n/translate";

export type SignInMethod = "password" | "phone";
export type SignInField = "email" | "password" | "phone" | "code";
export type SignInValues = Record<SignInField, string>;

export const emptyValues: SignInValues = { email: "", password: "", phone: "", code: "" };
export const isSignInField = (name: string): name is SignInField =>
  Object.hasOwn(emptyValues, name);
export const CODE_LENGTH = 6;

const checks: Record<SignInField, (value: string) => MessageKey | null> = {
  email: (value) =>
    /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(value.trim()) ? null : "signIn.problem.email",
  password: (value) => (value === "" ? "signIn.problem.password" : null),
  phone: (value) =>
    normalisePhone(value, DEFAULT_COUNTRY) === null ? "signIn.problem.phone" : null,
  code: (value) => (codeIn(value) === null ? "signIn.problem.code" : null),
};

/** Digits written together or in groups, such as `123 456` or `123-456`. */
const NUMBERS = /\d(?:[ \u00a0-]?\d)*/g;

/**
 * The code in what someone typed or pasted, which may be the whole message. Null when there is
 * none, and also when there are two that differ: only the person can say which one it is.
 */
export function codeIn(text: string): string | null {
  const codes = new Set(
    [...text.matchAll(NUMBERS)]
      .map(([number]) => number.replace(/\D/g, ""))
      .filter((digits) => digits.length === CODE_LENGTH),
  );
  const [only] = codes;
  return codes.size === 1 && only !== undefined ? only : null;
}

export type SignInProblems = Partial<Record<SignInField, MessageKey>>;

export function problemsIn(values: SignInValues, fields: readonly SignInField[]): SignInProblems {
  const problems: SignInProblems = {};
  for (const field of fields) {
    const problem = checks[field](values[field]);
    if (problem) problems[field] = problem;
  }
  return problems;
}

export type SignInRefusal =
  | { kind: "wrong"; until: number | null }
  | { kind: "expired" }
  | { kind: "passwordNeeded" }
  | { kind: "tooMany"; until: number | null; reference: string | null }
  | { kind: "field"; field: SignInField }
  | { kind: "unreachable" }
  | { kind: "broken"; until: number | null; reference: string | null };

const badField: Readonly<Partial<Record<ProblemCode, SignInField>>> = {
  invalid_email: "email",
  invalid_phone: "phone",
  unknown_country: "phone",
};

const MINUTE = 60_000;

/** Times are shown to the minute, so a wait is rounded up: trying at the time shown has to work. */
const shownUntil = (retryAt: number | null) =>
  retryAt === null ? null : Math.ceil(retryAt / MINUTE) * MINUTE;

/**
 * An unknown account, a wrong secret, a locked account and a disabled one all arrive as the same
 * answer and stay the same here. Telling them apart would tell a stranger who has an account.
 * Any of the answers may ask the person to wait.
 */
export function refusalOf({ problem }: MutationFailure): SignInRefusal {
  const { status, code, reference } = problem;
  const until = shownUntil(problem.retryAt);
  if (code === "unreachable") return { kind: "unreachable" };
  if (status === 401) return { kind: "wrong", until };
  if (status === 429) return { kind: "tooMany", until, reference };
  const field = Object.hasOwn(badField, code) ? badField[code] : undefined;
  return field ? { kind: "field", field } : { kind: "broken", until, reference };
}

export function refusalIn(state: MutationState): SignInRefusal | null {
  return state.kind === "failed" ? refusalOf(state.failure) : null;
}
