import type { ProblemCode } from "../../lib/api/problem";
import type { ApiFieldProblem } from "@easylocker/contracts";

import { moneyFromApi } from "../../lib/format/amount";
import { formatMoney, type TimeFormat } from "../../lib/format/values";
import type { MessageKey, Translator } from "../../lib/i18n/translate";
import { type DraftRefusal, SENT_BEFORE } from "./drafts";
import type { Field, FieldProblems, Section } from "./model";
import { fieldsOf, SECTIONS } from "./model";
import { namesOfGoods } from "./refusedGoods";

interface Refusal {
  message: MessageKey;
  /** Where the person fixes it. */
  field?: Field;
  /** The price on screen no longer stands. */
  needsNewPrice?: boolean;
  /** The collection address, the list of refused goods or the till on file no longer stands. */
  needsNewRules?: boolean;
  /** The same, with the numbers and names the server sent. Null when it sent none. */
  explain?: (details: Details, words: Words) => string | null;
}

type Details = Readonly<Record<string, unknown>>;
interface Words {
  t: Translator["t"];
  format: TimeFormat;
}

const textOf = (value: unknown) => (typeof value === "string" && value !== "" ? value : null);
const countOf = (value: unknown) => (typeof value === "number" ? value : null);
function amountOf(value: unknown): string | null {
  const { amount, currency } = (value ?? {}) as Record<string, unknown>;
  return typeof amount === "string" && typeof currency === "string"
    ? formatMoney(moneyFromApi(amount, currency))
    : null;
}

const priceGone: Refusal = { message: "book.refused.priceGone", needsNewPrice: true };
const placeClosed: Refusal = { message: "book.refused.placeClosed", field: "place" };
const dropOffClosed: Refusal = { message: "book.refused.dropOffClosed", field: "dropOff" };
const address: Refusal = { message: "book.refused.address", field: "address" };

const refusals: Readonly<Partial<Record<ProblemCode, Refusal>>> = {
  seller_not_active: { message: "book.refused.notActive" },
  quote_not_found: priceGone,
  quote_expired: priceGone,
  destination_mismatch: priceGone,
  invalid_quote_option: priceGone,
  price_changed: { message: "book.refused.priceChanged", needsNewPrice: true },
  quote_already_booked: { message: "book.refused.alreadyBooked" },
  [SENT_BEFORE]: { message: "book.sentBefore.body" },
  collection_address_needed: { message: "book.refused.collectionNeeded", needsNewRules: true },
  pickup_area_mismatch: {
    message: "book.refused.pickupMoved",
    needsNewPrice: true,
    needsNewRules: true,
    explain: ({ quoted_area, collection_area }, { t }) => {
      const [quoted, now] = [textOf(quoted_area), textOf(collection_area)];
      return quoted && now ? t("book.refused.pickupMoved.areas", { quoted, now }) : null;
    },
  },
  daily_parcel_limit: {
    message: "book.refused.dailyLimit",
    explain: ({ limit, resets_at }, { t, format }) => {
      const [count, at] = [countOf(limit), Date.parse(textOf(resets_at) ?? "")];
      if (count === null || Number.isNaN(at)) return null;
      const when = t("reference.at", { date: format.date(at), time: format.time(at) });
      return t("book.refused.dailyLimit.until", { limit: count, when });
    },
  },
  declared_value_needed: { message: "book.problem.declaredValue", field: "declaredValue" },
  declared_value_too_high: {
    message: "book.refused.valueTooHigh",
    field: "declaredValue",
    explain: ({ maximum }, { t }) => {
      const most = amountOf(maximum);
      return most && t("book.refused.valueTooHigh.most", { most });
    },
  },
  staffed_point_needed: {
    message: "book.refused.staffedPoint",
    field: "dropOff",
    explain: ({ first_parcels }, { t }) => {
      const count = countOf(first_parcels);
      return count === null ? null : t("book.refused.staffedPoint.first", { count });
    },
  },
  drop_off_not_found: dropOffClosed,
  drop_off_unavailable: dropOffClosed,
  contents_refused: {
    message: "book.problem.containsRefused",
    field: "refusedGoods",
    explain: ({ categories }, { t }) =>
      Array.isArray(categories) && categories.length > 0
        ? t("book.refused.goods", { goods: namesOfGoods(categories.map(String), t) })
        : null,
  },
  refused_goods_list_changed: {
    message: "book.refused.goodsListChanged",
    field: "refusedGoods",
    needsNewRules: true,
  },
  unknown_area: { message: "book.problem.unknownArea", field: "toArea" },
  address_not_found: address,
  address_without_area: address,
  no_route: { message: "book.refused.noRoute", field: "toArea" },
  location_not_found: placeClosed,
  location_unavailable: placeClosed,
  no_capacity: { message: "book.refused.placeFull", field: "place" },
  parcel_does_not_fit: { message: "book.problem.tooBig", field: "place" },
  till_needed: {
    message: "book.refused.tillNeeded",
    field: "payOnDelivery",
    needsNewRules: true,
  },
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

export function refusalFor(code: ProblemCode): Refusal | null {
  return Object.hasOwn(refusals, code) ? (refusals[code] ?? null) : null;
}

/** Null for a code this page does not know. */
export function explanationOf({ code, details }: DraftRefusal, words: Words): string | null {
  const known = refusalFor(code);
  return known && (known.explain?.(details ?? {}, words) ?? words.t(known.message));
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
  refused_goods: { field: "refusedGoods", message: "book.problem.refusedGoods" },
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
