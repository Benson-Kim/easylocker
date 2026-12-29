import type { BatchAnswer as Said } from "@easylocker/contracts";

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

/** What this app cannot do without. An earlier server says less than the contract. */
export type BatchAnswer = Pick<
  Said,
  "batch_id" | "device_id" | "acknowledged_through" | "conflict_at" | "device_status"
> &
  Partial<Pick<Said, "accepts">>;

/** A form of a record that only some servers can read. */
export type NewerForm = Said["accepts"][number];

const STATUSES: Readonly<Record<Said["device_status"], true>> = {
  REGISTERED: true,
  ACTIVE: true,
  SUSPENDED: true,
  REVOKED: true,
};

const isAnswer = hasAtLeast({
  batch_id: isText,
  device_id: isText,
  acknowledged_through: isWhole(0),
  conflict_at: orNull(isWhole(1)),
  device_status: isOneOf(...Object.keys(STATUSES)),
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
