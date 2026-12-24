import type { SignatureVerifier, Signer } from "../ports";
import { digest, isSignatureText, isSignedBy, type JsonObject, sign } from "./envelope";
import { type Check, hasExactly, HEX_32_BYTES, isRecord, isText, isWhole, matches } from "./shape";

const EVENT_DOMAIN = "easylocker/device-event/v1";
export const GENESIS_HASH = "0".repeat(64);

export type EventBody = {
  readonly device_id: string;
  readonly sequence: number;
  readonly kind: string;
  readonly payload: JsonObject;
  readonly occurred_at_ms: number;
  readonly idempotency_key: string;
  readonly prev_hash: string;
};

export type DeviceEvent = EventBody & { readonly signature: string };

const isEvent: Check = hasExactly({
  device_id: isText,
  sequence: isWhole(1),
  kind: isText,
  payload: isRecord,
  occurred_at_ms: isWhole(0),
  idempotency_key: isText,
  prev_hash: matches(HEX_32_BYTES),
  signature: isSignatureText,
});

export function parseEvent(value: unknown): DeviceEvent | null {
  return isEvent(value) ? (value as DeviceEvent) : null;
}

function bodyOf({ signature, ...body }: DeviceEvent): EventBody {
  void signature;
  return body;
}

export async function signEvent(body: EventBody, signer: Signer): Promise<DeviceEvent> {
  return { ...body, signature: await sign(EVENT_DOMAIN, body, signer) };
}

/** Leaves the signature out, so signing the same event twice cannot fork the chain. */
export function eventHash(event: DeviceEvent): string {
  return digest(EVENT_DOMAIN, bodyOf(event));
}

export function isEventSignedBy(event: DeviceEvent, verifier: SignatureVerifier): boolean {
  return isSignedBy(verifier, EVENT_DOMAIN, bodyOf(event), event.signature);
}
