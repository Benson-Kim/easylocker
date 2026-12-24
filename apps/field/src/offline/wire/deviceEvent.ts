import type { SignatureVerifier, Signer } from "../ports";
import {
  isMessageSignedBy,
  isSignedMessage,
  type JsonObject,
  messageHash,
  type Signed,
  signMessage,
} from "./envelope";
import { type Check, HEX_32_BYTES, isRecord, isText, isWhole, matches } from "./shape";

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

export type DeviceEvent = Signed<EventBody>;

const isEvent: Check = isSignedMessage({
  device_id: isText,
  sequence: isWhole(1),
  kind: matches(/^[A-Z][A-Z_]{0,63}$/),
  payload: isRecord,
  occurred_at_ms: isWhole(0),
  idempotency_key: isText,
  prev_hash: matches(HEX_32_BYTES),
});

export function parseEvent(value: unknown): DeviceEvent | null {
  return isEvent(value) ? (value as DeviceEvent) : null;
}

export function signEvent(body: EventBody, signer: Signer): Promise<DeviceEvent> {
  return signMessage(EVENT_DOMAIN, body, signer);
}

export function eventHash(event: DeviceEvent): string {
  return messageHash(EVENT_DOMAIN, event);
}

export function isEventSignedBy(event: DeviceEvent, verifier: SignatureVerifier): boolean {
  return isMessageSignedBy(EVENT_DOMAIN, event, verifier);
}
