import { REFERENCE_ALPHABET } from "../format/reference";

const REFERENCE_LENGTH = 8;

const refusals = {
  not_forwarded: [404, "There is nothing here."],
  unknown_parameter: [400, "This address has a parameter we do not know."],
  foreign_origin: [403, "This request did not come from our own page."],
  not_json: [415, "Send JSON."],
  request_too_large: [413, "The request is too large."],
  unauthenticated: [401, "Sign in to continue."],
  organisation_changed: [409, "You are working for another organisation now."],
  misconfigured: [500, "Something went wrong on our side."],
  /** The page stopped waiting. Nobody reads this answer; it keeps the log from showing an outage. */
  page_left: [499, "The page stopped waiting."],
  upstream_unreachable: [502, "We could not reach our system. Try again shortly."],
  upstream_unexpected: [502, "Something went wrong on our side."],
  upstream_timeout: [504, "Our system took too long to answer. Try again shortly."],
} as const satisfies Record<string, readonly [number, string]>;

export type ProxyRefusal = keyof typeof refusals;

/** The API's alphabet and length, so support reads both kinds the same way. */
export function newReference(): string {
  const limit = 256 - (256 % REFERENCE_ALPHABET.length);
  let reference = "";
  while (reference.length < REFERENCE_LENGTH) {
    const [byte = 0] = crypto.getRandomValues(new Uint8Array(1));
    if (byte < limit) reference += REFERENCE_ALPHABET[byte % REFERENCE_ALPHABET.length];
  }
  return reference;
}

/** Same shape as the API's own error body, so the client reads errors in one way. */
export function refusal(code: ProxyRefusal, reference: string): Response {
  const [status, message] = refusals[code];
  return Response.json({ error: { code, message, reference, fields: [] } }, { status });
}
