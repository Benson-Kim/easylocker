import type { ProblemCode } from "../../lib/api/problem";
import type { WriteTrouble } from "../../components/WriteProblem";
import type { MutationState } from "../../lib/api/useMutation";
import type { MessageKey } from "../../lib/i18n/translate";
import type { AccountDetails } from "./port";

export type PasswordField = "email" | "current" | "next";
export type PasswordProblems = Partial<Record<PasswordField, MessageKey>>;

const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

/** Only what is missing. How strong a password must be is for the server to judge. */
export function passwordProblems(
  form: Record<PasswordField, string>,
  needsCurrent: boolean,
): PasswordProblems {
  return {
    ...(EMAIL.test(form.email.trim()) ? {} : { email: "signIn.problem.email" as const }),
    ...(needsCurrent && form.current === "" ? { current: "account.problem.current" as const } : {}),
    ...(form.next === "" ? { next: "account.problem.next" as const } : {}),
  };
}

export type PasswordTrouble =
  | WriteTrouble
  | { kind: "field"; field: PasswordField; message: MessageKey }
  | { kind: "signInAgain" };

const badFields: Readonly<
  Partial<Record<ProblemCode, { field: PasswordField; message: MessageKey }>>
> = {
  sign_in_failed: { field: "current", message: "account.problem.wrong" },
  weak_password: { field: "next", message: "account.problem.weak" },
  invalid_email: { field: "email", message: "signIn.problem.email" },
};

export function passwordTrouble(state: MutationState): PasswordTrouble | null {
  if (state.kind !== "failed") return null;
  const { problem, isRefusal } = state.failure;
  if (!isRefusal) return { kind: "unknown" };
  if (problem.code === "proof_needed") return { kind: "signInAgain" };
  const bad = Object.hasOwn(badFields, problem.code) ? badFields[problem.code] : undefined;
  if (bad) return { kind: "field", ...bad };
  if (problem.status === 429) return { kind: "tooMany", until: problem.retryAt };
  return { kind: "broken", reference: problem.reference };
}

export const DETAILS = ["name", "phone", "email"] as const;
export type Detail = (typeof DETAILS)[number];
export type DetailsForm = Record<Detail, string>;

export const detailLabels = {
  name: "account.name",
  phone: "signIn.phone",
  email: "signIn.email",
} as const satisfies Record<Detail, MessageKey>;

export const detailsForm = ({ name, phone, email }: AccountDetails): DetailsForm => ({
  name,
  phone: phone ?? "",
  email: email ?? "",
});

export const changedDetails = (form: DetailsForm, base: AccountDetails): Detail[] =>
  DETAILS.filter((detail) => form[detail].trim() !== detailsForm(base)[detail]);
