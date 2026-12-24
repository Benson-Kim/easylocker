import type { ApiFieldProblem } from "@easylocker/contracts";

import type { MessageKey } from "../../lib/i18n/translate";
import type { Field, FieldProblems, Section } from "./model";
import { fieldsOf, SECTIONS } from "./model";

interface Refusal {
  message: MessageKey;
  /** Where the person fixes it. */
  field?: Field;
  /** The price on screen no longer stands. */
  needsNewPrice?: boolean;
}

const priceGone: Refusal = { message: "book.refused.priceGone", needsNewPrice: true };
const placeClosed: Refusal = { message: "book.refused.placeClosed", field: "place" };
const address: Refusal = { message: "book.refused.address", field: "address" };

const refusals: Readonly<Record<string, Refusal>> = {
  seller_not_active: { message: "book.refused.notActive" },
  quote_not_found: priceGone,
  quote_expired: priceGone,
  destination_mismatch: priceGone,
  invalid_quote_option: priceGone,
  price_changed: { message: "book.refused.priceChanged", needsNewPrice: true },
  quote_already_booked: { message: "book.refused.alreadyBooked" },
  address_not_found: address,
  address_without_area: address,
  no_route: { message: "book.refused.noRoute", field: "toArea" },
  location_not_found: placeClosed,
  location_unavailable: placeClosed,
  no_capacity: { message: "book.refused.placeFull", field: "place" },
  parcel_does_not_fit: { message: "book.problem.tooBig", field: "place" },
  recipient_must_prepay: { message: "book.refused.mustPrepay", field: "payOnDelivery" },
  pay_on_delivery_paused: { message: "book.refused.payOnDeliveryPaused", field: "payOnDelivery" },
  phone_not_confirmed: { message: "book.problem.phoneAgain", field: "phoneAgain" },
  invalid_phone: { message: "book.problem.phone", field: "phone" },
  prohibited_items_not_accepted: { message: "book.problem.acceptsRule", field: "acceptsRule" },
  organisation_changed: { message: "book.refused.organisationChanged" },
  missing_permission: { message: "book.refused.noPermission" },
  too_many_requests: { message: "book.refused.tooMany" },
  validation_failed: { message: "book.refused.fields" },
};

export function refusalFor(code: string): Refusal | null {
  return Object.hasOwn(refusals, code) ? (refusals[code] ?? null) : null;
}

const byLocation: Readonly<Record<string, { field: Field; message: MessageKey }>> = {
  "recipient.name": { field: "name", message: "book.problem.name" },
  "recipient.phone": { field: "phone", message: "book.problem.phone" },
  "recipient.phone.number": { field: "phone", message: "book.problem.phone" },
  "recipient.phone.confirmation": { field: "phoneAgain", message: "book.problem.phoneAgain" },
  "recipient.email": { field: "email", message: "book.problem.email" },
  "size.length_mm": { field: "lengthCm", message: "book.problem.side" },
  "size.width_mm": { field: "widthCm", message: "book.problem.side" },
  "size.height_mm": { field: "heightCm", message: "book.problem.side" },
  "size.weight_g": { field: "weightKg", message: "book.problem.weight" },
  contents: { field: "contents", message: "book.problem.contents" },
  declared_value: { field: "declaredValue", message: "book.problem.amount" },
  pay_on_delivery: { field: "payOnDelivery", message: "book.problem.amount" },
  accepts_prohibited_items_rule: { field: "acceptsRule", message: "book.problem.acceptsRule" },
  text: { field: "address", message: "book.problem.address" },
  landmark: { field: "landmark", message: "book.problem.landmark" },
  area: { field: "toArea", message: "book.problem.toArea" },
  from_area: { field: "fromArea", message: "book.problem.fromArea" },
  to_area: { field: "toArea", message: "book.problem.toArea" },
};

/** The server's field errors on the fields of this form. Any it cannot place are left out. */
export function fieldProblemsFrom(fields: readonly ApiFieldProblem[]): FieldProblems {
  const problems: FieldProblems = {};
  for (const { location } of fields) {
    const found = byLocation[location.slice(1).join(".")];
    if (found) problems[found.field] = found.message;
  }
  return problems;
}

export function sectionOf(problems: FieldProblems): Section | null {
  return SECTIONS.find((section) => fieldsOf[section].some((field) => problems[field])) ?? null;
}
