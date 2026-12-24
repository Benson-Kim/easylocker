import { sha256Hex } from "../crypto";
import { OfflineError } from "../errors";

export type JsonValue =
  string | number | boolean | null | readonly JsonValue[] | { readonly [key: string]: JsonValue };
export type JsonObject = { readonly [key: string]: JsonValue };

const ASCII = /^[\x20-\x7e]*$/;
const LONE_SURROGATE = /[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/;

function refuse(what: string): never {
  throw new OfflineError("NOT_ENCODABLE", `a signed message cannot carry ${what}`);
}

function encode(value: unknown): string {
  if (value === null || typeof value === "boolean") return String(value);
  if (typeof value === "number") {
    if (!Number.isSafeInteger(value)) refuse("a fraction or an unsafe number");
    return JSON.stringify(value);
  }
  if (typeof value === "string") {
    if (LONE_SURROGATE.test(value)) refuse("broken text");
    return JSON.stringify(value);
  }
  if (Array.isArray(value)) return `[${value.map(encode).join(",")}]`;
  if (typeof value !== "object") return refuse("a missing value");
  const entries = Object.entries(value).sort(([a], [b]) => (a < b ? -1 : 1));
  const fields = entries.map(([key, item]) => {
    if (!ASCII.test(key)) refuse("a field name beyond ASCII");
    return `${JSON.stringify(key)}:${encode(item)}`;
  });
  return `{${fields.join(",")}}`;
}

/** RFC 8785 for objects, arrays, text, whole numbers, booleans and null. */
export function canonicalJson(value: JsonValue): string {
  return encode(value);
}

/** The bytes that are hashed and signed. The domain keeps message types apart. */
export function framed(domain: string, body: JsonObject): Uint8Array {
  return new TextEncoder().encode(`${domain}\n${canonicalJson(body)}`);
}

export function digest(domain: string, body: JsonObject): string {
  return sha256Hex(framed(domain, body));
}
