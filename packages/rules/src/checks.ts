import { InvalidRuleInputError } from "./errors";

export function requireInteger(value: unknown, minimum = 0, maximum = Number.MAX_SAFE_INTEGER) {
  if (!Number.isSafeInteger(value) || Number(value) < minimum || Number(value) > maximum) {
    throw new InvalidRuleInputError("a number is missing, not whole or out of range");
  }
}

export function requireFlag(value: unknown) {
  if (typeof value !== "boolean") {
    throw new InvalidRuleInputError("a yes/no value is missing");
  }
}

export function requireMember(value: string, allowed: ReadonlySet<string>) {
  if (!allowed.has(value)) {
    throw new InvalidRuleInputError("a value is not one of the known names");
  }
}
