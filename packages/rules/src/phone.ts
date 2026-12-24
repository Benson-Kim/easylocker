import { requireString } from "./checks";
import { InvalidRuleInputError } from "./errors";
import { cleanPasted } from "./text";

interface PhoneCountry {
  readonly callingCode: string;
  readonly trunkPrefix: string;
  readonly mobile: RegExp;
}

const SUFFIX_DIGITS = 4;

const PHONE_COUNTRIES: ReadonlyMap<string, PhoneCountry> = new Map([
  ["KE", { callingCode: "254", trunkPrefix: "0", mobile: /^[17][0-9]{8}$/ }],
  ["RO", { callingCode: "40", trunkPrefix: "0", mobile: /^7[0-9]{8}$/ }],
]);

function withoutPrefix(digits: string, prefix: string): string {
  return digits.startsWith(prefix) ? digits.slice(prefix.length) : digits;
}

function fromNational(country: PhoneCountry, digits: string): string | null {
  const national = withoutPrefix(digits, country.trunkPrefix);
  return country.mobile.test(national) ? `+${country.callingCode}${national}` : null;
}

function fromInternational(country: PhoneCountry, digits: string): string | null {
  if (!digits.startsWith(country.callingCode)) return null;
  return fromNational(country, digits.slice(country.callingCode.length));
}

export function normalisePhone(text: string, defaultCountry: string): string | null {
  requireString(text);
  const home = PHONE_COUNTRIES.get(defaultCountry);
  if (home === undefined) {
    throw new InvalidRuleInputError("no phone rule is registered for this country");
  }
  const compact = cleanPasted(text).replace(/[ .()-]/g, "");
  const international = /^(?:\+|00)([0-9]+)$/.exec(compact)?.[1];
  if (international !== undefined) {
    for (const country of PHONE_COUNTRIES.values()) {
      const number = fromInternational(country, international);
      if (number !== null) return number;
    }
    return null;
  }
  if (!/^[0-9]+$/.test(compact)) return null;
  return fromNational(home, compact) ?? fromInternational(home, compact);
}

export function phoneSuffix(e164: string): string {
  requireString(e164);
  if (!/^\+[1-9][0-9]{7,14}$/.test(e164)) {
    throw new InvalidRuleInputError("the phone number is not in E.164 form");
  }
  return e164.slice(-SUFFIX_DIGITS);
}
