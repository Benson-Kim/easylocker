import { isTooLong, LONGEST } from "../../lib/format/limits";
import { type FitProblem, fitProblems, normalisePhone, type ParcelSize } from "@easylocker/rules";

import { typedAmount, typedMeasure } from "../../lib/format/amount";
import { DEFAULT_COUNTRY } from "../../lib/format/defaults";
import type { MessageKey } from "../../lib/i18n/translate";
import {
  HEAVIEST_PARCEL_KG,
  SIZE_PRESETS,
  type SizePresetId,
  WEIGHT_BANDS_KG,
} from "../../lib/parcelSizes";
import type {
  BookingRequest,
  ChosenPlace,
  DestinationKind,
  QuoteOption,
  QuoteRequest,
  RefusedGoodsAnswer,
  RefusedGoodsList,
  SavedRecipient,
  ServiceCode,
} from "./port";

export interface BookingForm {
  /** The saved recipient this started from, as it was then. */
  saved: SavedRecipient | null;
  name: string;
  phone: string;
  phoneAgain: string;
  email: string;
  /** Picked instead of measured. What is typed below wins over it. */
  sizePreset: SizePresetId | null;
  /** The top of the band that was picked. What is typed as the weight wins over it. */
  weightBand: number | null;
  lengthCm: string;
  widthCm: string;
  heightCm: string;
  weightKg: string;
  contents: string;
  declaredValue: string;
  /** Neither the goods nor the seller are named to the buyer before the phone was checked. */
  isDiscreet: boolean;
  acceptsRule: boolean;
  /** Null until the person has answered. */
  refusedGoods: RefusedGoodsAnswer | null;
  /** The area of the seller's collection address. Nobody types it. */
  fromArea: string;
  /** True when the seller takes the parcel to a point instead of waiting for a rider. */
  isDroppedOff: boolean;
  dropOff: ChosenPlace | null;
  kind: DestinationKind;
  toArea: string;
  address: string;
  landmark: string;
  place: ChosenPlace | null;
  service: ServiceCode | null;
  payOnDelivery: string;
}

export const emptyForm: BookingForm = {
  saved: null,
  name: "",
  phone: "",
  phoneAgain: "",
  email: "",
  sizePreset: null,
  weightBand: null,
  lengthCm: "",
  widthCm: "",
  heightCm: "",
  weightKg: "",
  contents: "",
  declaredValue: "",
  isDiscreet: false,
  acceptsRule: false,
  refusedGoods: null,
  fromArea: "",
  isDroppedOff: false,
  dropOff: null,
  kind: "DOOR",
  toArea: "",
  address: "",
  landmark: "",
  place: null,
  service: null,
  payOnDelivery: "",
};

export const SECTIONS = ["recipient", "parcel", "destination", "service", "payment"] as const;
export type Section = (typeof SECTIONS)[number];
export const STEPS = [...SECTIONS, "review"] as const;
export type Step = (typeof STEPS)[number];

/** What is really asked for this parcel, in order. A locker takes no payment, so that step goes. */
export const stepsFor = (form: BookingForm, rules: BookingRules): readonly Step[] =>
  STEPS.filter((step) => step !== "payment" || whyNoPayment(form, rules) !== "locker");
export type Field = Exclude<
  keyof BookingForm,
  "saved" | "kind" | "isDroppedOff" | "sizePreset" | "weightBand"
>;
export type FieldProblems = Partial<Record<Field, MessageKey>>;

export const fieldsOf: Record<Section, readonly Field[]> = {
  recipient: ["name", "phone", "phoneAgain", "email"],
  parcel: [
    "lengthCm",
    "widthCm",
    "heightCm",
    "weightKg",
    "contents",
    "declaredValue",
    "refusedGoods",
    "acceptsRule",
  ],
  destination: ["fromArea", "dropOff", "toArea", "address", "landmark", "place"],
  service: ["service"],
  payment: ["payOnDelivery"],
};

const SIDES = ["lengthCm", "widthCm", "heightCm"] as const;
type Sides = Pick<BookingForm, (typeof SIDES)[number]>;
type Measures = Sides & Pick<BookingForm, "sizePreset" | "weightBand" | "weightKg">;

/** A preset says how big a parcel is and nothing about its weight, which only the seller knows. */
export function sidesOf(id: SizePresetId): Sides {
  const { lengthCm, widthCm, heightCm } =
    SIZE_PRESETS.find((preset) => preset.id === id) ?? SIZE_PRESETS[0];
  return { lengthCm: `${lengthCm}`, widthCm: `${widthCm}`, heightCm: `${heightCm}` };
}

export const hasTypedSize = (form: Sides) => SIDES.some((name) => !isBlank(form[name]));
export const hasTypedWeight = ({ weightKg }: Pick<BookingForm, "weightKg">) => !isBlank(weightKg);

/** What counts: whatever was typed, and otherwise what was picked. */
function measuresUsed(form: Measures): Sides & Pick<BookingForm, "weightKg"> {
  const { sizePreset, weightBand } = form;
  return {
    ...(sizePreset && !hasTypedSize(form) ? sidesOf(sizePreset) : form),
    weightKg: weightBand !== null && !hasTypedWeight(form) ? `${weightBand}` : form.weightKg,
  };
}

/** Values that came back as numbers, as the choices they were. Any others stay typed. */
export function asPicked(typed: Sides & Pick<BookingForm, "weightKg">): Measures {
  const preset = SIZE_PRESETS.find(({ id }) =>
    Object.entries(sidesOf(id)).every(([name, value]) => typed[name as keyof Sides] === value),
  );
  const band = WEIGHT_BANDS_KG.find((top) => `${top}` === typed.weightKg);
  const { lengthCm, widthCm, heightCm, weightKg } = typed;
  return {
    sizePreset: preset?.id ?? null,
    weightBand: band ?? null,
    ...(preset ? { lengthCm: "", widthCm: "", heightCm: "" } : { lengthCm, widthCm, heightCm }),
    weightKg: band === undefined ? weightKg : "",
  };
}

const MM_PER_CM = 10;
const G_PER_KG = 1000;
const LONGEST_MM = 5_000;
const HEAVIEST_G = HEAVIEST_PARCEL_KG * G_PER_KG;
const SHORTEST_ADDRESS = 3;
const EMAIL = /^[^@\s]+@[^@\s]+\.[^@\s]+$/;

const side = (text: string) => within(typedMeasure(text, MM_PER_CM), LONGEST_MM);
const weight = (text: string) => within(typedMeasure(text, G_PER_KG), HEAVIEST_G);

function within(value: number | null, most: number): number | null {
  return value !== null && value <= most ? value : null;
}

export function sizeOf(form: BookingForm): ParcelSize | null {
  const used = measuresUsed(form);
  const lengthMm = side(used.lengthCm);
  const widthMm = side(used.widthCm);
  const heightMm = side(used.heightCm);
  const weightG = weight(used.weightKg);
  if (lengthMm === null || widthMm === null || heightMm === null || weightG === null) return null;
  return { lengthMm, widthMm, heightMm, weightG };
}

export function placeProblems(form: BookingForm, limit: ParcelSize): FitProblem[] {
  const size = sizeOf(form);
  return size ? fitProblems(size, limit) : [];
}

const phoneOf = (text: string) => normalisePhone(text, DEFAULT_COUNTRY);
const isBlank = (text: string) => text.trim() === "";
/** Why the recipient cannot pay on delivery. Null when they can. */
export function whyNoPayment(
  { kind }: Pick<BookingForm, "kind">,
  { payOnDelivery }: Pick<BookingRules, "payOnDelivery">,
): "locker" | "noTill" | null {
  // No person hands the parcel over at a locker, so nobody can look at the payment there.
  if (kind === "LOCKER") return "locker";
  return payOnDelivery === false ? "noTill" : null;
}

/** What the server decides and the form is checked against. Null while it is not known. */
export interface BookingRules {
  areas: readonly string[] | null;
  goods: RefusedGoodsList | null;
  /**
   * Whether the server takes pay on delivery from this seller now, which needs a till. Null while
   * nobody knows: an amount may then be typed, and the server decides when it is sent.
   */
  payOnDelivery: boolean | null;
}
const nothingKnown: BookingRules = { areas: null, goods: null, payOnDelivery: true };

/** The server ignores case and spacing in the name of an area. */
const areaKey = (name: string) => name.trim().split(/\s+/).join(" ").toLowerCase();

export function isKnownArea(name: string, { areas }: BookingRules): boolean {
  return areas === null || areas.some((area) => areaKey(area) === areaKey(name));
}

/** The area by the name everyone else reads, however it was typed. */
export function listedArea(name: string, { areas }: BookingRules): string {
  return areas?.find((area) => areaKey(area) === areaKey(name)) ?? name.trim();
}

/** The areas someone may mean by a part of a name. A whole name means that area only. */
export function areasLike(typed: string, { areas }: BookingRules): readonly string[] {
  const wanted = areaKey(typed);
  if (wanted === "" || areas === null) return [];
  const whole = areas.filter((area) => areaKey(area) === wanted);
  return whole.length > 0 ? whole : areas.filter((area) => areaKey(area).includes(wanted));
}

/** An answer to an older list says nothing about the newest one. */
export function currentAnswer(
  { refusedGoods }: BookingForm,
  { goods }: BookingRules,
): RefusedGoodsAnswer | null {
  return refusedGoods && (goods === null || goods.version === refusedGoods.listVersion)
    ? refusedGoods
    : null;
}

/** With no side at all there is one question open, not three. */
function typedSide(form: BookingForm, name: keyof Sides): MessageKey | null {
  return hasTypedSize(form) && side(form[name]) === null ? "book.problem.side" : null;
}

const tooLong = (text: string, longest: number): MessageKey | null =>
  isTooLong(text, longest) ? "field.tooLong" : null;

type Check = (form: BookingForm, rules: BookingRules) => MessageKey | null;

const checks: Record<Field, Check> = {
  name: ({ name }) => (isBlank(name) ? "book.problem.name" : tooLong(name, LONGEST.recipientName)),
  phone: ({ phone }) => (phoneOf(phone) === null ? "book.problem.phone" : null),
  phoneAgain: ({ phone, phoneAgain }) =>
    phoneOf(phoneAgain) !== phoneOf(phone) ? "book.problem.phoneAgain" : null,
  email: ({ email }) =>
    !isBlank(email) && !EMAIL.test(email.trim()) ? "book.problem.email" : null,
  lengthCm: (form) =>
    !hasTypedSize(form) && form.sizePreset === null
      ? "book.problem.size"
      : typedSide(form, "lengthCm"),
  widthCm: (form) => typedSide(form, "widthCm"),
  heightCm: (form) => typedSide(form, "heightCm"),
  weightKg: ({ weightKg, weightBand }) => {
    if (isBlank(weightKg)) return weightBand === null ? "book.problem.weightNeeded" : null;
    if ((typedMeasure(weightKg, G_PER_KG) ?? 0) > HEAVIEST_G) return "book.problem.tooHeavy";
    return weight(weightKg) === null ? "book.problem.weight" : null;
  },
  isDiscreet: () => null,
  contents: ({ contents }) => {
    if (isBlank(contents)) return "book.problem.contents";
    return tooLong(contents, LONGEST.contents);
  },
  declaredValue: ({ declaredValue }) => {
    if (isBlank(declaredValue)) return "book.problem.declaredValue";
    return typedAmount(declaredValue) === null ? "book.problem.amount" : null;
  },
  refusedGoods: (form, rules) => {
    const answer = currentAnswer(form, rules);
    if (!answer) return "book.problem.refusedGoods";
    return answer.contains.length > 0 ? "book.problem.containsRefused" : null;
  },
  acceptsRule: ({ acceptsRule }) => (acceptsRule ? null : "book.problem.acceptsRule"),
  fromArea: ({ fromArea }) => (isBlank(fromArea) ? "book.problem.fromArea" : null),
  dropOff: ({ isDroppedOff, dropOff }) =>
    isDroppedOff && !dropOff ? "book.problem.dropOff" : null,
  toArea: ({ kind, toArea }, rules) => {
    if (kind !== "DOOR") return null;
    if (isBlank(toArea)) return "book.problem.toArea";
    return isKnownArea(toArea, rules) ? null : "book.problem.unknownArea";
  },
  address: ({ kind, address }) => {
    if (kind !== "DOOR") return null;
    if (address.trim().length < SHORTEST_ADDRESS) return "book.problem.address";
    return tooLong(address, LONGEST.address);
  },
  landmark: ({ kind, landmark }) => (kind === "DOOR" ? tooLong(landmark, LONGEST.landmark) : null),
  place: (form) => {
    if (form.kind === "DOOR") return null;
    if (!form.place) return "book.problem.place";
    if (placeProblems(form, form.place.limit).length === 0) return null;
    return form.kind === "LOCKER" ? "book.problem.tooBigForLocker" : "book.problem.tooBig";
  },
  service: ({ service }) => (service === null ? "book.problem.service" : null),
  payOnDelivery: (form, rules) =>
    whyNoPayment(form, rules) === null &&
    !isBlank(form.payOnDelivery) &&
    typedAmount(form.payOnDelivery) === null
      ? "book.problem.amount"
      : null,
};

export function problemsIn(
  form: BookingForm,
  sections: readonly Section[],
  rules: BookingRules = nothingKnown,
): FieldProblems {
  const problems: FieldProblems = {};
  for (const field of sections.flatMap((section) => fieldsOf[section])) {
    const problem = checks[field](form, rules);
    if (problem) problems[field] = problem;
  }
  return problems;
}

export type AddressValues = Record<"area" | "text" | "landmark", string>;
export type AddressProblems = Partial<Record<keyof AddressValues, MessageKey>>;

export function addressProblems({ area, text, landmark }: AddressValues, rules: BookingRules) {
  const problems: AddressProblems = {};
  if (isBlank(area)) problems.area = "book.problem.fromArea";
  else if (!isKnownArea(area, rules)) problems.area = "book.problem.unknownArea";
  if (text.trim().length < SHORTEST_ADDRESS) problems.text = "book.problem.address";
  else if (isTooLong(text, LONGEST.address)) problems.text = "field.tooLong";
  if (isTooLong(landmark, LONGEST.landmark)) problems.landmark = "field.tooLong";
  return problems;
}

/** What each field settles about others, so that putting one right also clears the rest. */
const settles: Partial<Record<keyof BookingForm, readonly Field[]>> = {
  sizePreset: ["lengthCm", "widthCm", "heightCm", "place"],
  weightBand: ["weightKg", "place"],
  lengthCm: ["lengthCm", "place"],
  widthCm: ["widthCm", "lengthCm", "place"],
  heightCm: ["heightCm", "lengthCm", "place"],
  weightKg: ["weightKg", "place"],
  phone: ["phone", "phoneAgain"],
  kind: ["toArea", "address", "landmark", "place", "payOnDelivery"],
  isDroppedOff: ["dropOff"],
};

export const changedFields = (before: BookingForm, after: BookingForm) =>
  (Object.keys(after) as (keyof BookingForm)[]).filter((name) => after[name] !== before[name]);

/** What is still wrong after a change: only what the change did not touch. */
export function problemsLeft(
  problems: FieldProblems,
  changed: readonly (keyof BookingForm)[],
): FieldProblems {
  const settled = new Set<string>(
    changed.flatMap((name): readonly string[] => settles[name] ?? [name]),
  );
  return Object.fromEntries(Object.entries(problems).filter(([field]) => !settled.has(field)));
}

export function hasProblems(problems: FieldProblems): boolean {
  return Object.keys(problems).length > 0;
}

/** Null until the form says enough to ask for a price. */
export function quoteRequestOf(
  form: BookingForm,
  rules: BookingRules = nothingKnown,
): QuoteRequest | null {
  const size = sizeOf(form);
  const fromArea = form.fromArea.trim();
  if (!size || fromArea === "") return null;
  if (form.kind !== "DOOR") {
    return form.place && placeProblems(form, form.place.limit).length === 0
      ? { fromArea, size, to: { placeId: form.place.id } }
      : null;
  }
  const area = listedArea(form.toArea, rules);
  return area === "" || !isKnownArea(area, rules) ? null : { fromArea, size, to: { area } };
}

export function bookingRequest(
  form: BookingForm,
  option: QuoteOption,
  addressId: string | null,
  rules: Pick<BookingRules, "payOnDelivery">,
): BookingRequest {
  const size = sizeOf(form);
  const destinationId = form.kind === "DOOR" ? addressId : (form.place?.id ?? null);
  const declaredValue = typedAmount(form.declaredValue);
  const { refusedGoods } = form;
  if (!size || !destinationId || declaredValue === null || !refusedGoods)
    throw new Error("The booking is not complete");
  return {
    quote: option.quote,
    destination: { kind: form.kind, id: destinationId },
    recipient: {
      name: form.name.trim(),
      phone: form.phone.trim(),
      phoneAgain: form.phoneAgain.trim(),
      email: form.email.trim() || null,
    },
    size,
    contents: form.contents.trim(),
    isDiscreet: form.isDiscreet,
    declaredValue,
    refusedGoods,
    dropOffId: dropOffOf(form)?.id ?? null,
    acceptsRule: form.acceptsRule,
    payOnDelivery: payOnDeliveryOf(form, rules),
  };
}

export function dropOffOf({ isDroppedOff, dropOff }: BookingForm): ChosenPlace | null {
  return isDroppedOff ? dropOff : null;
}

/** An amount someone typed that nobody will be asked for. Null when there is none. */
export function removedPayOnDelivery(form: BookingForm, rules: BookingRules): string | null {
  const typed = whyNoPayment(form, rules) === null ? null : typedAmount(form.payOnDelivery);
  return Number(typed) > 0 ? typed : null;
}

export function payOnDeliveryOf(form: BookingForm, rules: Pick<BookingRules, "payOnDelivery">) {
  return whyNoPayment(form, rules) === null ? (typedAmount(form.payOnDelivery) ?? "0") : "0";
}

export function withRecipient(form: BookingForm, saved: SavedRecipient): BookingForm {
  const { name, phone, email } = saved;
  return { ...form, saved, name, phone, phoneAgain: phone, email: email ?? "" };
}

export type RecipientDraft = Pick<BookingForm, "name" | "phone" | "phoneAgain" | "email">;
export type RecipientField = "name" | "phone" | "email";
export const RECIPIENT_FIELDS: readonly RecipientField[] = ["name", "phone", "email"];

const comparable = (field: RecipientField, value: string) =>
  field === "phone" ? (phoneOf(value) ?? value.trim()) : value.trim();

/** What the person changed since picking a saved recipient. */
export function recipientChanges(form: BookingForm): RecipientField[] {
  const { saved } = form;
  if (!saved) return [];
  return RECIPIENT_FIELDS.filter(
    (field) => comparable(field, form[field]) !== comparable(field, saved[field] ?? ""),
  );
}

export function recipientClashes(form: BookingForm, theirs: SavedRecipient): RecipientField[] {
  return recipientChanges(form).filter(
    (field) =>
      comparable(field, theirs[field] ?? "") !== comparable(field, form[field]) &&
      comparable(field, theirs[field] ?? "") !== comparable(field, form.saved?.[field] ?? ""),
  );
}

/** Starts from the newest saved values and puts back only what this person chose to keep. */
export function settleRecipient(
  form: BookingForm,
  theirs: SavedRecipient,
  keepsMine: (field: RecipientField) => boolean,
): BookingForm {
  const clashes = recipientClashes(form, theirs);
  const mine = recipientChanges(form).filter(
    (field) => !clashes.includes(field) || keepsMine(field),
  );
  const next = withRecipient(form, theirs);
  for (const field of mine) next[field] = form[field];
  if (mine.includes("phone")) next.phoneAgain = form.phoneAgain;
  return next;
}

export function isStarted(form: BookingForm): boolean {
  // The collection area is filled in by itself, so it says nothing about this booking.
  const typed = { ...form, fromArea: emptyForm.fromArea };
  return JSON.stringify(typed) !== JSON.stringify(emptyForm);
}
