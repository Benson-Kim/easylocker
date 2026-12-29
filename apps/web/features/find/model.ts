import { normalisePhone, parseTrackingNumber } from "@easylocker/rules";

import { DEFAULT_COUNTRY } from "../../lib/format/defaults";

export type Typed = "tracking" | "mistyped" | "phone" | "other";

const DIGITS_ONLY = /^[\d -]+$/;
const TRACKING_LENGTH = 13;

/** What was typed, so that a number with a wrong digit is never searched for and never "not found". */
export function whatWasTyped(text: string): Typed {
  if (parseTrackingNumber(text) !== null) return "tracking";
  if (normalisePhone(text, DEFAULT_COUNTRY) !== null) return "phone";
  const digits = text.replace(/\D/g, "").length;
  const isNumber = DIGITS_ONLY.test(text.trim());
  if (isNumber && Math.abs(digits - TRACKING_LENGTH) <= 1) return "mistyped";
  return isNumber && digits === 4 ? "phone" : "other";
}
