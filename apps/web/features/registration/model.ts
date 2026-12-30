import type { ProblemCode } from "../../lib/api/problem";
import { isTooLong, LONGEST } from "../../lib/format/limits";
import { normaliseIdentifier, normalisePhone } from "@easylocker/rules";

import type { MutationState } from "../../lib/api/useMutation";
import { DEFAULT_COUNTRY } from "../../lib/format/defaults";
import type { MessageKey } from "../../lib/i18n/translate";
import type { DocumentKind, LegalType, NewSeller, Registration } from "./port";

export interface SellerForm {
  legalType: LegalType;
  name: string;
  taxNumber: string;
  phone: string;
  email: string;
  address: string;
}

export const emptyForm: SellerForm = {
  legalType: "individual",
  name: "",
  taxNumber: "",
  phone: "",
  email: "",
  address: "",
};

export type SellerField = Exclude<keyof SellerForm, "legalType">;
export type SellerProblems = Partial<Record<SellerField, MessageKey>>;
export type Step = "type" | "details" | "documents";

export const stepsOf = (takesDocuments: boolean): readonly Step[] =>
  takesDocuments ? ["type", "details", "documents"] : ["type", "details"];

const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const isBlank = (text: string) => text.trim() === "";

function isTaxNumber(text: string, legalType: LegalType): boolean {
  return normaliseIdentifier(DEFAULT_COUNTRY, legalType, "KRA_PIN", text) !== null;
}

export function problemsIn(form: SellerForm): SellerProblems {
  const problems: SellerProblems = {};
  const isBusiness = form.legalType === "business";
  if (isBlank(form.name)) problems.name = "register.problem.name";
  else if (isTooLong(form.name, LONGEST.organisationName)) problems.name = "field.tooLong";
  if (normalisePhone(form.phone, DEFAULT_COUNTRY) === null) {
    problems.phone = "signIn.problem.phone";
  }
  if (!isBlank(form.email) && !EMAIL.test(form.email.trim())) {
    problems.email = "signIn.problem.email";
  }
  const isTaxNeeded = isBusiness || !isBlank(form.taxNumber);
  if (isTaxNeeded && !isTaxNumber(form.taxNumber, form.legalType)) {
    problems.taxNumber = "register.problem.taxNumber";
  }
  if (isBusiness && isBlank(form.address)) problems.address = "register.problem.address";
  else if (isBusiness && isTooLong(form.address, LONGEST.address)) {
    problems.address = "field.tooLong";
  }
  return problems;
}

export function newSeller(form: SellerForm): NewSeller {
  return {
    legalType: form.legalType,
    name: form.name.trim(),
    phone: form.phone.trim(),
    email: form.email.trim() || null,
    address: form.address.trim() || null,
    taxNumber: form.taxNumber.trim() || null,
  };
}

const documents: Record<LegalType, readonly DocumentKind[]> = {
  individual: ["ID_FRONT", "ID_BACK"],
  business: ["REGISTRATION", "TAX"],
};
export const documentsFor = (legalType: LegalType) => documents[legalType];

export type RegisterProblem =
  | { kind: "field"; field: SellerField; message: MessageKey }
  | { kind: "tooMany"; until: number | null }
  | { kind: "noPermission" }
  | { kind: "staff" }
  | { kind: "unknown" }
  | { kind: "broken"; reference: string | null };

const badFields: Readonly<
  Partial<Record<ProblemCode, { field: SellerField; message: MessageKey }>>
> = {
  invalid_tax_number: { field: "taxNumber", message: "register.problem.taxNumber" },
  invalid_phone: { field: "phone", message: "signIn.problem.phone" },
  invalid_email: { field: "email", message: "signIn.problem.email" },
};

export function registerProblem(state: MutationState): RegisterProblem | null {
  if (state.kind !== "failed") return null;
  const { problem, isRefusal } = state.failure;
  if (!isRefusal) return { kind: "unknown" };
  if (problem.status === 429) return { kind: "tooMany", until: problem.retryAt };
  if (problem.code === "staff_stay_outside") return { kind: "staff" };
  if (problem.status === 403) return { kind: "noPermission" };
  const bad = Object.hasOwn(badFields, problem.code) ? badFields[problem.code] : undefined;
  return bad ? { kind: "field", ...bad } : { kind: "broken", reference: problem.reference };
}

export type Standing = "waiting" | "documentRejected" | "approved" | "suspended" | "closed";

export function standingOf({ status, documents: sent }: Registration): Standing {
  if (sent?.some(({ review }) => review === "REJECTED")) return "documentRejected";
  switch (status) {
    case "pending":
      return "waiting";
    case "active":
      return "approved";
    case "suspended":
      return "suspended";
    default:
      return "closed";
  }
}
