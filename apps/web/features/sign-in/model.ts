import { normalisePhone } from "@easylocker/rules";

import type { MutationFailure, MutationState } from "../../lib/api/useMutation";
import { DEFAULT_COUNTRY } from "../../lib/format/defaults";
import type { MessageKey } from "../../lib/i18n/translate";

export type SignInMethod = "password" | "phone";
export type SignInField = "email" | "password" | "phone" | "code";
export type SignInValues = Record<SignInField, string>;

export const emptyValues: SignInValues = { email: "", password: "", phone: "", code: "" };
export const CODE_LENGTH = 6;

const checks: Record<SignInField, (value: string) => MessageKey | null> = {
  email: (value) =>
    /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(value.trim()) ? null : "signIn.problem.email",
  password: (value) => (value === "" ? "signIn.problem.password" : null),
  phone: (value) =>
    normalisePhone(value, DEFAULT_COUNTRY) === null ? "signIn.problem.phone" : null,
  code: (value) => (digitsOf(value).length === CODE_LENGTH ? null : "signIn.problem.code"),
};

export function digitsOf(code: string): string {
  return code.replace(/\D/g, "");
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
  | { kind: "wrong" }
  | { kind: "expired" }
  | { kind: "tooMany"; until: number | null; reference: string | null }
  | { kind: "field"; field: SignInField }
  | { kind: "unreachable" }
  | { kind: "broken"; reference: string | null };

const badField: Readonly<Record<string, SignInField>> = {
  invalid_email: "email",
  invalid_phone: "phone",
  unknown_country: "phone",
};

/**
 * An unknown account, a wrong secret, a locked account and a disabled one all arrive as the same
 * answer and stay the same here. Telling them apart would tell a stranger who has an account.
 */
export function refusalOf({ problem }: MutationFailure): SignInRefusal {
  const { status, code, reference, retryAt } = problem;
  if (code === "unreachable") return { kind: "unreachable" };
  if (status === 401) return { kind: "wrong" };
  if (status === 429) return { kind: "tooMany", until: retryAt, reference };
  const field = Object.hasOwn(badField, code) ? badField[code] : undefined;
  return field ? { kind: "field", field } : { kind: "broken", reference };
}

export function refusalIn(state: MutationState): SignInRefusal | null {
  return state.kind === "failed" ? refusalOf(state.failure) : null;
}
