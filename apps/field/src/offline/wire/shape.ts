export type Check = (value: unknown) => boolean;

type Fields = Readonly<Record<string, Check>>;

export const HEX_32_BYTES = /^[0-9a-f]{64}$/;
export const HEX_64_BYTES = /^[0-9a-f]{128}$/;

export const isText: Check = (value) =>
  typeof value === "string" && value.length > 0 && [...value].length <= 200;

export const matches =
  (pattern: RegExp): Check =>
  (value) =>
    typeof value === "string" && pattern.test(value);

export const isWhole =
  (minimum: number, maximum = Number.MAX_SAFE_INTEGER): Check =>
  (value) =>
    Number.isSafeInteger(value) && Number(value) >= minimum && Number(value) <= maximum;

export const isFlag: Check = (value) => typeof value === "boolean";

export const isOneOf =
  (...allowed: readonly unknown[]): Check =>
  (value) =>
    allowed.includes(value);

export const orNull =
  (check: Check): Check =>
  (value) =>
    value === null || check(value);

export const isListOf =
  (check: Check): Check =>
  (value) =>
    Array.isArray(value) && value.every(check);

export function isRecord(value: unknown): value is Readonly<Record<string, unknown>> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

/** Every required field is present and right, optional ones are right if present, and no others. */
export const hasExactly =
  (required: Fields, optional: Fields = {}): Check =>
  (value) => {
    if (!isRecord(value)) return false;
    const known = { ...required, ...optional };
    return (
      Object.keys(required).every((name) => Object.hasOwn(value, name)) &&
      Object.entries(value).every(
        ([name, item]) => Object.hasOwn(known, name) && known[name]?.(item) === true,
      )
    );
  };

/** Like `hasExactly` without optional fields, but a field added later is ignored. */
export const hasAtLeast =
  (required: Fields): Check =>
  (value) =>
    isRecord(value) &&
    Object.entries(required).every(
      ([name, check]) => Object.hasOwn(value, name) && check(value[name]),
    );
