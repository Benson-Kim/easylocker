import type { DeviceStatus } from "@easylocker/rules";

import type { DeviceEvent } from "./deviceEvent";
import type { Position } from "./payloads";
import { hasAtLeast, isOneOf, isText, isWhole, orNull } from "./shape";

export interface EventBatch {
  readonly batch_id: string;
  readonly device_id: string;
  readonly sent_at_ms: number;
  readonly events: readonly DeviceEvent[];
  /** Where the phone was at events that hold only a hash of it. The hash says which is which. */
  readonly positions?: readonly (Position & { readonly salt: string })[];
}

/** `acknowledged_through` is the highest sequence up to which the server holds every event. */
export interface BatchAnswer {
  readonly batch_id: string;
  readonly device_id: string;
  readonly acknowledged_through: number;
  /** The lowest sequence in this batch under which the server holds a different event. */
  readonly conflict_at: number | null;
  readonly device_status: DeviceStatus;
  /** The newer forms this server can read. An earlier server does not say. */
  readonly accepts?: unknown;
}

const isAnswer = hasAtLeast({
  batch_id: isText,
  device_id: isText,
  acknowledged_through: isWhole(0),
  conflict_at: orNull(isWhole(1)),
  device_status: isOneOf("REGISTERED", "ACTIVE", "SUSPENDED", "REVOKED"),
});

/** Whatever is no list of names is nothing: this must never stop a phone from sending. */
export function formsIn({ accepts }: BatchAnswer): readonly string[] {
  return Array.isArray(accepts) ? accepts.filter((name) => typeof name === "string") : [];
}

/** Null when the answer is malformed or belongs to another batch or device. */
export function parseAnswer(value: unknown, batch: EventBatch): BatchAnswer | null {
  if (!isAnswer(value)) return null;
  const answer = value as BatchAnswer;
  const isOurs = answer.batch_id === batch.batch_id && answer.device_id === batch.device_id;
  return isOurs ? answer : null;
}
