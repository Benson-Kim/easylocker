import { parseTrackingNumber } from "@easylocker/rules";

const LONG_NUMBER = /\+?\d(?:[\s.()-]?\d){5,}/g;
const TAX_NUMBER = /\b[AP]\s?\d{9}\s?[A-Z]\b/i;
const OUR_OWN =
  /[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|\b\d{4}-\d{2}-\d{2}\b/gi;

/** A code, a phone number or an ID number, as far as its length tells. Parcel numbers are not. */
export function hasLongNumber(text: string): boolean {
  return (text.match(LONG_NUMBER) ?? []).some((one) => parseTrackingNumber(one) === null);
}

/** The same for something that is about to be stored, where our own ids and dates are no secret. */
export function mayHoldSecret(value: unknown): boolean {
  const text = JSON.stringify(value).replace(OUR_OWN, " ");
  return TAX_NUMBER.test(text) || hasLongNumber(text);
}
