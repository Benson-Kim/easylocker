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
  /** The end of the code in large print: what people read out, and look for on a shelf. */
  mark: string;
  recipient: string;
  phone: string;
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

/**
 * One digit fewer than a recipient types beside the collection code, so a label gives away neither
 * half of what opens a parcel.
 */
const SHOWN_DIGITS = 3;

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
  const { trackingNumber, recipient, destination, size } = parcel;
  return {
    service: t("app.name"),
    scanned: trackingNumber,
    code: formatTrackingNumber(trackingNumber),
    mark: trackingNumber.slice(-MARK_DIGITS),
    recipient: calledBy(recipient.name),
    phone: t("label.phoneEnds", {
      digits: recipient.phone.replace(/\D/g, "").slice(-SHOWN_DIGITS),
    }),
    kind: t(kinds[destination.kind]),
    destination: destination.words,
    size: `${sizeWords(size, { t })}, ${weightWords(size.weightG, { t })}`,
  };
}
