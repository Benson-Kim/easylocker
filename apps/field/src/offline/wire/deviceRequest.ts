import type { SignatureVerifier, Signer } from "../ports";
import { signedProperly } from "../signing";

/** Keeps a request made for one thing from being used for another. */
export type RequestPurpose = "pair" | "sync" | "grants" | "left-behind" | "pay-to" | "outcomes";

export const SIGNATURE_HEADER = "Device-Signature";
const REQUEST_DOMAIN = "easylocker/device-request/v1";

export function requestMessage(purpose: RequestPurpose, body: Uint8Array): Uint8Array {
  const start = new TextEncoder().encode(`${REQUEST_DOMAIN}\n${purpose}\n`);
  const message = new Uint8Array(start.length + body.length);
  message.set(start);
  message.set(body, start.length);
  return message;
}

export function isRequestSignedBy(
  purpose: RequestPurpose,
  body: Uint8Array,
  signature: string,
  verifier: SignatureVerifier,
): boolean {
  return verifier.accepts(requestMessage(purpose, body), signature);
}

/** `body` must be the very bytes that are sent. */
export function signRequest(
  purpose: RequestPurpose,
  body: Uint8Array,
  signer: Signer,
): Promise<string> {
  const message = requestMessage(purpose, body);
  return signedProperly(
    () => signer.sign(message),
    (signature) => signer.accepts(message, signature),
  );
}
