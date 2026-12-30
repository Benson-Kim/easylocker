import type { ProblemCode } from "../../lib/api/problem";
import { isTooLong, LONGEST } from "../../lib/format/limits";
import { normalisePhone } from "@easylocker/rules";

import type { MutationState } from "../../lib/api/useMutation";
import { DEFAULT_COUNTRY } from "../../lib/format/defaults";
import { formatPhone } from "../../lib/format/phone";
import type { MessageKey } from "../../lib/i18n/translate";
import type { NewRecipient, RecipientAddress, RecipientChange, SavedRecipient } from "./port";

export interface RecipientForm {
  name: string;
  phone: string;
  phoneAgain: string;
  email: string;
  area: string;
  address: string;
  landmark: string;
}

export const emptyForm: RecipientForm = {
  name: "",
  phone: "",
  phoneAgain: "",
  email: "",
  area: "",
  address: "",
  landmark: "",
};

export type FormField = keyof RecipientForm;
export type FormProblems = Partial<Record<FormField, MessageKey>>;

export function formOf({ name, phone, email, address }: SavedRecipient): RecipientForm {
  return {
    name,
    phone,
    phoneAgain: phone,
    email: email ?? "",
    area: address?.area ?? "",
    address: address?.text ?? "",
    landmark: address?.landmark ?? "",
  };
}

const joined = (...parts: (string | null | undefined)[]) =>
  parts
    .map((part) => part?.trim())
    .filter(Boolean)
    .join(", ");

export const addressWords = (address: RecipientAddress | null) =>
  address ? joined(address.area, address.text, address.landmark) : "";

export interface RecipientRow {
  key: string;
  name: string;
  phone: string;
  /** Empty when none is saved. */
  address: string;
  editHref: string;
  sendHref: string;
}

export const recipientHref = (id: string) => `/recipients/${encodeURIComponent(id)}`;

export function recipientRow({ id, name, phone, address }: SavedRecipient): RecipientRow {
  return {
    key: id,
    name,
    phone: formatPhone(phone),
    address: addressWords(address),
    editHref: recipientHref(id),
    sendHref: `/book?${new URLSearchParams({ to: id })}`,
  };
}

const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;
const SHORTEST_ADDRESS = 3;
const phoneOf = (text: string) => normalisePhone(text, DEFAULT_COUNTRY);
const areaKey = (name: string) => name.trim().split(/\s+/).join(" ").toLowerCase();

/** The area by the name everyone else reads. Null when we do not serve it. */
function listedArea(name: string, areas: readonly string[] | null): string | null {
  if (areas === null) return name.trim();
  return areas.find((area) => areaKey(area) === areaKey(name)) ?? null;
}

const hasAddress = ({ area, address, landmark }: RecipientForm) =>
  joined(area, address, landmark) !== "";

export function problemsIn(form: RecipientForm, areas: readonly string[] | null): FormProblems {
  const problems: FormProblems = {};
  if (form.name.trim() === "") problems.name = "book.problem.name";
  else if (isTooLong(form.name, LONGEST.recipientName)) problems.name = "field.tooLong";
  const phone = phoneOf(form.phone);
  if (phone === null) problems.phone = "book.problem.phone";
  else if (phoneOf(form.phoneAgain) !== phone) problems.phoneAgain = "book.problem.phoneAgain";
  const email = form.email.trim();
  if (email !== "" && !EMAIL.test(email)) problems.email = "book.problem.email";
  if (hasAddress(form)) {
    if (form.area.trim() === "") problems.area = "book.problem.toArea";
    else if (listedArea(form.area, areas) === null) problems.area = "book.problem.unknownArea";
    if (form.address.trim().length < SHORTEST_ADDRESS) problems.address = "book.problem.address";
    else if (isTooLong(form.address, LONGEST.address)) problems.address = "field.tooLong";
    if (isTooLong(form.landmark, LONGEST.landmark)) problems.landmark = "field.tooLong";
  }
  return problems;
}

export function newRecipient(form: RecipientForm, areas: readonly string[] | null): NewRecipient {
  return {
    name: form.name.trim(),
    phone: { number: form.phone.trim(), again: form.phoneAgain.trim() },
    email: form.email.trim() || null,
    address: hasAddress(form)
      ? {
          area: listedArea(form.area, areas) ?? form.area.trim(),
          text: form.address.trim(),
          landmark: form.landmark.trim() || null,
        }
      : null,
  };
}

/** What a person edits as one thing. An address is chosen whole, never half of each. */
export type Part = "name" | "phone" | "email" | "address";
export const PARTS: readonly Part[] = ["name", "phone", "email", "address"];

/** For reading, and for telling two values apart. */
export function partOf(form: RecipientForm, part: Part): string {
  if (part === "address") return joined(form.area, form.address, form.landmark);
  if (part === "phone") return formatPhone(form.phone);
  return form[part].trim();
}

function isSame(part: Part, one: RecipientForm, other: RecipientForm): boolean {
  if (part !== "phone") return partOf(one, part) === partOf(other, part);
  const [a, b] = [phoneOf(one.phone), phoneOf(other.phone)];
  return a === null || b === null ? one.phone.trim() === other.phone.trim() : a === b;
}

export function changedParts(form: RecipientForm, saved: SavedRecipient): Part[] {
  return PARTS.filter((part) => !isSame(part, form, formOf(saved)));
}

export function recipientChange(
  form: RecipientForm,
  saved: SavedRecipient,
  areas: readonly string[] | null,
): RecipientChange {
  const values = newRecipient(form, areas);
  const change: RecipientChange = { id: saved.id, version: saved.version };
  for (const part of changedParts(form, saved)) Object.assign(change, { [part]: values[part] });
  return change;
}

/** Where both this person and someone else changed the same thing to something different. */
export function clashingParts(
  form: RecipientForm,
  before: SavedRecipient,
  theirs: SavedRecipient,
): Part[] {
  const newest = formOf(theirs);
  return changedParts(form, before).filter(
    (part) => !isSame(part, form, newest) && !isSame(part, newest, formOf(before)),
  );
}

const fieldsOf: Record<Part, readonly FormField[]> = {
  name: ["name"],
  phone: ["phone", "phoneAgain"],
  email: ["email"],
  address: ["area", "address", "landmark"],
};

/** The newest copy, with only what this person changed and chose to keep. */
export function settled(
  form: RecipientForm,
  before: SavedRecipient,
  theirs: SavedRecipient,
  keepsMine: (part: Part) => boolean,
): RecipientForm {
  const clashes = clashingParts(form, before, theirs);
  const next = formOf(theirs);
  for (const part of changedParts(form, before)) {
    if (clashes.includes(part) && !keepsMine(part)) continue;
    for (const field of fieldsOf[part]) next[field] = form[field];
  }
  return next;
}

export type SaveProblem =
  | { kind: "alreadySaved" }
  | { kind: "changed" }
  | { kind: "gone" }
  | { kind: "field"; field: FormField; message: MessageKey }
  | { kind: "noPermission" }
  | { kind: "tooMany"; until: number | null }
  | { kind: "unknown" }
  | { kind: "broken"; reference: string | null };

const badFields: Readonly<Partial<Record<ProblemCode, { field: FormField; message: MessageKey }>>> =
  {
    invalid_phone: { field: "phone", message: "book.problem.phone" },
    phone_not_confirmed: { field: "phoneAgain", message: "book.problem.phoneAgain" },
    invalid_email: { field: "email", message: "book.problem.email" },
    unknown_area: { field: "area", message: "book.problem.unknownArea" },
  };

export function saveProblem(state: MutationState): SaveProblem | null {
  if (state.kind !== "failed") return null;
  const { problem, isRefusal } = state.failure;
  const { code, status, reference } = problem;
  if (!isRefusal) return { kind: "unknown" };
  if (code === "recipient_already_saved") return { kind: "alreadySaved" };
  if (code === "stale_version") return { kind: "changed" };
  if (status === 404) return { kind: "gone" };
  if (status === 403) return { kind: "noPermission" };
  if (status === 429) return { kind: "tooMany", until: problem.retryAt };
  const bad = Object.hasOwn(badFields, code) ? badFields[code] : undefined;
  return bad ? { kind: "field", ...bad } : { kind: "broken", reference };
}
