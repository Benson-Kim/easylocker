import { ALGORITHMS, sha256Hex } from "../crypto";
import { OfflineError } from "../errors";
import type { Algorithm, Signer, SignatureVerifier } from "../ports";
import { type Check, type Fields, hasExactly, HEX_64_BYTES, isOneOf, matches } from "./shape";

/** The message types that are signed or hashed. The domain keeps them apart. */
export type Domain =
  | "easylocker/device-event/v1"
  | "easylocker/grant-batch/v1"
  /** On this device only: proof that a new key signs correctly. */
  | "easylocker-field/key-test/v1"
  /** On this device only: the checksum of a stored event. */
  | "easylocker-field/stored-event/v1";

export type JsonValue =
  string | number | boolean | null | readonly JsonValue[] | { readonly [key: string]: JsonValue };
export type JsonObject = { readonly [key: string]: JsonValue };

const DEEPEST_LEVEL = 16;
const FIELD_NAME = /^[a-z][a-z0-9_]*$/;
const LONE_SURROGATE = /[\uD800-\uDBFF](?![\uDC00-\uDFFF])|(?<![\uD800-\uDBFF])[\uDC00-\uDFFF]/;

function refuse(what: string): never {
  throw new OfflineError("NOT_ENCODABLE", `a signed message cannot carry ${what}`);
}

function encode(value: unknown, level: number): string {
  if (value === null || typeof value === "boolean") return String(value);
  if (typeof value === "number") {
    if (!Number.isSafeInteger(value)) refuse("a fraction or an unsafe number");
    return JSON.stringify(value);
  }
  if (typeof value === "string") {
    if (LONE_SURROGATE.test(value)) refuse("broken text");
    return JSON.stringify(value);
  }
  if (typeof value !== "object") return refuse("a missing value");
  if (level > DEEPEST_LEVEL) refuse(`more than ${DEEPEST_LEVEL} levels`);
  if (Array.isArray(value)) return `[${value.map((item) => encode(item, level + 1)).join(",")}]`;
  const entries = Object.entries(value).sort(([a], [b]) => (a < b ? -1 : 1));
  const fields = entries.map(([key, item]) => {
    if (!FIELD_NAME.test(key)) refuse("a field name that is not lower-case snake case");
    return `${JSON.stringify(key)}:${encode(item, level + 1)}`;
  });
  return `{${fields.join(",")}}`;
}

/** The one text form of a signed message: RFC 8785 with fewer things allowed. */
export function canonicalJson(value: JsonValue): string {
  return encode(value, 1);
}

function isCanonical(value: unknown): boolean {
  try {
    encode(value, 1);
    return true;
  } catch {
    return false;
  }
}

/** The bytes that are hashed and signed. */
export function framed(domain: Domain, body: JsonObject): Uint8Array {
  return new TextEncoder().encode(`${domain}\n${canonicalJson(body)}`);
}

export function digest(domain: Domain, body: JsonObject): string {
  return sha256Hex(framed(domain, body));
}

const FORMAT_VERSION = 1;

/** What every signed message carries besides its own fields. */
export type Signed<Body extends JsonObject> = Body & {
  readonly v: typeof FORMAT_VERSION;
  readonly alg: Algorithm;
  readonly key_id: string;
  readonly signature: string;
};

/** Exactly the given fields and the shared ones, in a form that can be signed. */
export function isSignedMessage(fields: Fields): Check {
  const hasFields = hasExactly({
    ...fields,
    v: isOneOf(FORMAT_VERSION),
    alg: isOneOf(...ALGORITHMS),
    key_id: matches(/^[0-9a-f]{32}$/),
    signature: matches(HEX_64_BYTES),
  });
  return (value) => hasFields(value) && isCanonical(value);
}

export async function signMessage<Body extends JsonObject>(
  domain: Domain,
  body: Body,
  signer: Signer,
): Promise<Signed<Body>> {
  const { alg, keyId } = signer;
  const addressed = { ...body, v: FORMAT_VERSION, alg, key_id: keyId } as const;
  return { ...addressed, signature: await signer.sign(framed(domain, addressed)) };
}

function signedPart({ signature, ...rest }: Signed<JsonObject>): JsonObject {
  void signature;
  return rest;
}

/** Leaves the signature out, because two valid signatures of one message can differ. */
export function messageHash(domain: Domain, message: Signed<JsonObject>): string {
  return digest(domain, signedPart(message));
}

/** A message that names another algorithm or key than the registered one is not genuine. */
export function isMessageSignedBy(
  domain: Domain,
  message: Signed<JsonObject>,
  verifier: SignatureVerifier,
): boolean {
  return (
    message.alg === verifier.alg &&
    message.key_id === verifier.keyId &&
    verifier.accepts(framed(domain, signedPart(message)), message.signature)
  );
}
