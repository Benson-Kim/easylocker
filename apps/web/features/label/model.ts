import { sizeWords, weightWords } from "../../lib/format/parcel";
import { formatTrackingNumber } from "../../lib/format/values";
import type { Translator } from "../../lib/i18n/translate";
import type { LabelParcel } from "./port";

export type Paper = "a6" | "a4";
export const PAPERS: readonly Paper[] = ["a6", "a4"];

export interface LabelWords {
  service: string;
  /** Inside the square code: the tracking number and nothing else. */
  scanned: string;
  code: string;
  /**
   * The end of the code in large print: what a buyer reads out from their SMS, and what a shop
   * tells two buyers of one name apart by.
   */
  mark: string;
  recipient: string;
  kind: string;
  destination: string;
  size: string;
}

/** More than this and a small label needs smaller print to stay in one piece. In characters. */
const LONG = 40;
const LONGEST = 200;

export function crowding({ recipient, destination }: LabelWords): "long" | "longest" | null {
  const length = recipient.length + destination.length;
  if (length > LONGEST) return "longest";
  return length > LONG ? "long" : null;
}

const BETWEEN = "[\\s().-]*";
/** Kenyan numbers however they are written, and any other with its country in front. */
const PHONE = new RegExp(
  [
    `[(+]*(?<!\\d)(?:254|0)${BETWEEN}[17](?:${BETWEEN}\\d){8}`,
    "(?<!\\d)[17]\\d{8}(?!\\d)",
    "\\+\\d(?:[\\s().-]*\\d){8,}",
  ].join("|"),
  "g",
);

/**
 * People type phone numbers into names and addresses. The end of the buyer's number opens a parcel
 * together with the number printed here, so none of it goes on a label, not even one digit.
 */
const withoutPhones = (text: string) =>
  text
    .replace(PHONE, " ")
    .replace(/\s+(?=[\s,]|$)/g, "")
    .trim();

/** Not a name by itself: "Mama Njeri" is not looked for under "Mama". */
const TITLES = new Set(
  (
    "mr mrs ms miss dr prof eng hon rev pastor pst fr father sr sister br bro sis bishop imam " +
    "sheikh ustadh haji capt mama baba bw bwana bi bibi mzee nyanya babu shosho dada kaka madam sir"
  ).split(" "),
);

/**
 * Enough to ask for somebody and too little to look them up. A label is read by everyone in the
 * shop; whoever holds the parcel has the whole name on their own screen.
 */
export function calledBy(name: string): string {
  const words = name.trim().split(/\s+/);
  const isTitle = (word: string) => TITLES.has(word.toLowerCase().replace(/\./g, ""));
  const first = words.findIndex((word) => !isTitle(word));
  return words.slice(0, first === -1 ? words.length : first + 1).join(" ");
}

const MARK_DIGITS = 5;

const kinds = {
  DOOR: "destination.door",
  POINT: "destination.point",
  LOCKER: "destination.locker",
} as const;

export function labelWords(parcel: LabelParcel, { t }: Pick<Translator, "t">): LabelWords {
  const { trackingNumber, recipientName, destination, size } = parcel;
  return {
    service: t("app.name"),
    scanned: trackingNumber,
    code: formatTrackingNumber(trackingNumber),
    mark: trackingNumber.slice(-MARK_DIGITS),
    recipient: calledBy(withoutPhones(recipientName)),
    kind: t(kinds[destination.kind]),
    destination: withoutPhones(destination.words),
    size: `${sizeWords(size, { t })}, ${weightWords(size.weightG, { t })}`,
  };
}
