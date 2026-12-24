import { InvalidRuleInputError } from "./errors";

export type PartyType = "individual" | "business";
export type IdentifierKind = "KRA_PIN" | "BUSINESS_REGISTRATION" | "CNP" | "CUI";
type Validator = (value: string) => string | null;

const KE_REGISTRATION =
  /^(?:(?:PVT|PLC|CLG|LLP|BN)-[A-Z0-9]{6,8}|(?:CPR|BN|LLP)\/[0-9]{4}\/[0-9]{1,7}|C\.[0-9]{1,7})$/;

const CNP_WEIGHTS = [2, 7, 9, 1, 4, 6, 3, 5, 8, 2, 7, 9];
const CNP_CENTURIES: Readonly<Record<string, readonly number[]>> = {
  "1": [1900],
  "2": [1900],
  "3": [1800],
  "4": [1800],
  "5": [2000],
  "6": [2000],
  "7": [1900, 2000],
  "8": [1900, 2000],
  "9": [1900, 2000],
};
const CUI_WEIGHTS = [7, 5, 3, 2, 1, 7, 5, 3, 2];

function pattern(expression: RegExp): Validator {
  return (value) => (expression.test(value) ? value : null);
}

function daysInMonth(year: number, month: number): number {
  if (month === 2) {
    return year % 4 === 0 && (year % 100 !== 0 || year % 400 === 0) ? 29 : 28;
  }
  return [4, 6, 9, 11].includes(month) ? 30 : 31;
}

function isDate(year: number, month: number, day: number): boolean {
  return month >= 1 && month <= 12 && day >= 1 && day <= daysInMonth(year, month);
}

function weightedSum(digits: string, weights: readonly number[]): number {
  return weights.reduce((sum, weight, index) => sum + weight * Number(digits[index]), 0);
}

const cnp: Validator = (value) => {
  if (!/^[1-9][0-9]{12}$/.test(value)) return null;
  const year = Number(value.slice(1, 3));
  const month = Number(value.slice(3, 5));
  const day = Number(value.slice(5, 7));
  const centuries = CNP_CENTURIES[value.charAt(0)] ?? [];
  if (!centuries.some((century) => isDate(century + year, month, day))) return null;
  const remainder = weightedSum(value, CNP_WEIGHTS) % 11;
  return Number(value[12]) === (remainder === 10 ? 1 : remainder) ? value : null;
};

const cui: Validator = (value) => {
  const digits = /^(?:RO)?([1-9][0-9]{1,9})$/.exec(value)?.[1];
  if (digits === undefined) return null;
  const check = ((weightedSum(digits.slice(0, -1).padStart(9, "0"), CUI_WEIGHTS) * 10) % 11) % 10;
  return Number(digits.at(-1)) === check ? digits : null;
};

const REGISTRY: ReadonlyMap<string, ReadonlyMap<IdentifierKind, Validator>> = new Map([
  ["KE/individual", new Map<IdentifierKind, Validator>([["KRA_PIN", pattern(/^A[0-9]{9}[A-Z]$/)]])],
  [
    "KE/business",
    new Map<IdentifierKind, Validator>([
      ["KRA_PIN", pattern(/^P[0-9]{9}[A-Z]$/)],
      ["BUSINESS_REGISTRATION", pattern(KE_REGISTRATION)],
    ]),
  ],
  ["RO/individual", new Map<IdentifierKind, Validator>([["CNP", cnp]])],
  ["RO/business", new Map<IdentifierKind, Validator>([["CUI", cui]])],
]);

function validatorsFor(
  country: string,
  partyType: PartyType,
): ReadonlyMap<IdentifierKind, Validator> {
  const validators = REGISTRY.get(`${country}/${partyType}`);
  if (validators === undefined) {
    throw new InvalidRuleInputError(
      "no identifiers are registered for this country and party type",
    );
  }
  return validators;
}

export function identifierKinds(country: string, partyType: PartyType): IdentifierKind[] {
  return [...validatorsFor(country, partyType).keys()];
}

function asciiUpper(value: string): string {
  return value.replace(/[a-z]/g, (letter) => letter.toUpperCase());
}

export function normaliseIdentifier(
  country: string,
  partyType: PartyType,
  kind: IdentifierKind,
  value: string,
): string | null {
  const validator = validatorsFor(country, partyType).get(kind);
  if (validator === undefined) {
    throw new InvalidRuleInputError("this party type does not use this kind of identifier");
  }
  return validator(asciiUpper(value.replaceAll(" ", "")));
}
