import type { ProblemCode } from "../../lib/api/problem";
import { isTooLong, LONGEST } from "../../lib/format/limits";
import { normalisePhone } from "@easylocker/rules";

import type { DetailItem } from "../../components/DetailList";
import type { NoticeTone } from "../../components/Notice";
import type { WriteTrouble } from "../../components/WriteProblem";
import type { MutationState } from "../../lib/api/useMutation";
import { DEFAULT_COUNTRY } from "../../lib/format/defaults";
import { formatPhone } from "../../lib/format/phone";
import type { MessageKey, Translator } from "../../lib/i18n/translate";
import type { ContactChange, OrganisationDetails } from "./port";

type Words = Pick<Translator, "t">;

export type Standing = "active" | "pending" | "suspended" | "closed";
const standings: readonly Standing[] = ["active", "pending", "suspended"];

export interface OrganisationScreen {
  standing: Standing;
  /** What the standing means for booking. Null while everything is as it should be. */
  notice: { tone: NoticeTone; title: string; body: string } | null;
  legal: DetailItem[];
  contact: DetailItem[];
  canEdit: boolean;
}

function noticeFor(standing: Standing, reason: string | null, { t }: Words) {
  if (standing === "active") return null;
  const body = t(`organisation.notice.${standing}.body`);
  return {
    tone: standing === "pending" ? ("moving" as const) : ("attention" as const),
    title: t(`organisation.notice.${standing}.title`),
    body: reason ? `${body} ${t("organisation.reason", { reason })}` : body,
  };
}

export function organisationScreen(details: OrganisationDetails, words: Words): OrganisationScreen {
  const { t } = words;
  const { status, name, legalType, taxNumber, phone, email, address } = details;
  // A standing this page does not know never reads as one that may book.
  const standing = standings.find((one) => one === status) ?? "closed";
  return {
    standing,
    notice: noticeFor(standing, details.stoppedBecause, words),
    canEdit: standing !== "closed",
    legal: [
      { label: t(`organisation.name.${legalType}`), value: name },
      ...(taxNumber ? [{ label: t("organisation.taxNumber"), value: taxNumber }] : []),
      { label: t("organisation.type"), value: t(`organisation.type.${legalType}`) },
    ],
    contact: [
      { label: t("signIn.phone"), value: formatPhone(phone) },
      ...(email ? [{ label: t("organisation.email"), value: email }] : []),
      ...(address ? [{ label: t("recipients.address"), value: address }] : []),
    ],
  };
}

export const PARTS = ["phone", "email", "address"] as const;
export type Part = (typeof PARTS)[number];
export type ContactField = Part | "phoneAgain";
export type ContactForm = Record<ContactField, string>;
export type ContactProblems = Partial<Record<ContactField, MessageKey>>;

export const partLabels = {
  phone: "signIn.phone",
  email: "organisation.email",
  address: "recipients.address",
} as const satisfies Record<Part, MessageKey>;

export const formOf = ({ phone, email, address }: OrganisationDetails): ContactForm => ({
  phone,
  phoneAgain: phone,
  email: email ?? "",
  address: address ?? "",
});

/** As people read it, for saying what somebody else saved. */
export const partWords = (form: ContactForm, part: Part) =>
  part === "phone" ? formatPhone(form.phone) : form[part].trim();

const phoneOf = (text: string) => normalisePhone(text, DEFAULT_COUNTRY);

const plain = (form: ContactForm, part: Part) =>
  part === "phone" ? (phoneOf(form.phone) ?? form.phone.trim()) : form[part].trim();

export const changedParts = (form: ContactForm, base: OrganisationDetails): Part[] =>
  PARTS.filter((part) => plain(form, part) !== plain(formOf(base), part));

const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

/** Only what was changed is checked, so an old value never stops a new one. */
export function problemsIn(form: ContactForm, base: OrganisationDetails): ContactProblems {
  const changed = changedParts(form, base);
  const problems: ContactProblems = {};
  if (changed.includes("phone")) {
    const phone = phoneOf(form.phone);
    if (phone === null) problems.phone = "admin.problem.phone";
    else if (phoneOf(form.phoneAgain) !== phone) problems.phoneAgain = "book.problem.phoneAgain";
  }
  const email = form.email.trim();
  if (changed.includes("email") && email !== "" && !EMAIL.test(email)) {
    problems.email = "signIn.problem.email";
  }
  if (changed.includes("address") && isTooLong(form.address, LONGEST.address)) {
    problems.address = "field.tooLong";
  }
  return problems;
}

export function contactChange(
  organisationId: string,
  form: ContactForm,
  base: OrganisationDetails,
): ContactChange {
  const changed = changedParts(form, base);
  return {
    organisationId,
    version: base.version,
    ...(changed.includes("phone") ? { phone: form.phone.trim() } : {}),
    ...(changed.includes("email") ? { email: form.email.trim() || null } : {}),
    ...(changed.includes("address") ? { address: form.address.trim() || null } : {}),
  };
}

/** What both changed, each to something else. */
export const clashingParts = (
  form: ContactForm,
  base: OrganisationDetails,
  theirs: OrganisationDetails,
): Part[] =>
  changedParts(form, base).filter(
    (part) =>
      changedParts(formOf(theirs), base).includes(part) &&
      plain(form, part) !== plain(formOf(theirs), part),
  );

/** Their newer copy, with what this person changed and chose to keep. */
export function settled(
  form: ContactForm,
  base: OrganisationDetails,
  theirs: OrganisationDetails,
  keepsMine: (part: Part) => boolean,
): ContactForm {
  const kept = changedParts(form, base).filter(keepsMine);
  const mine = Object.fromEntries(kept.map((part) => [part, form[part]]));
  return {
    ...formOf(theirs),
    ...mine,
    ...(kept.includes("phone") ? { phoneAgain: form.phoneAgain } : {}),
  };
}

export type ContactTrouble =
  WriteTrouble | { kind: "field"; part: Part; message: MessageKey } | { kind: "signInAgain" };

const badFields: Readonly<Partial<Record<ProblemCode, { part: Part; message: MessageKey }>>> = {
  invalid_phone: { part: "phone", message: "admin.problem.phone" },
  invalid_email: { part: "email", message: "signIn.problem.email" },
};

/** Closing an organisation is a change to it as well, so both send the person back to look. */
const CHANGED = new Set<ProblemCode>(["stale_version", "organisation_closed"]);

export function contactTrouble(state: MutationState): ContactTrouble | null {
  if (state.kind !== "failed") return null;
  const { problem, isRefusal } = state.failure;
  if (!isRefusal) return { kind: "unknown" };
  if (CHANGED.has(problem.code)) return { kind: "changed" };
  if (problem.code === "proof_needed") return { kind: "signInAgain" };
  const bad = Object.hasOwn(badFields, problem.code) ? badFields[problem.code] : undefined;
  if (bad) return { kind: "field", ...bad };
  if (problem.status === 403) return { kind: "noPermission" };
  if (problem.status === 404) return { kind: "gone" };
  if (problem.status === 429) return { kind: "tooMany", until: problem.retryAt };
  return { kind: "broken", reference: problem.reference };
}
