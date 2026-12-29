import type { DeviceEvent } from "../offline/wire/deviceEvent";
import type { Outcome } from "./outcomes";

export type RecordState =
  /** On this phone only. */
  | "WAITING"
  /** The server has it and has not said more. */
  | "SENT"
  | "CONFIRMED"
  /** The other side has not recorded it, so the rider still answers for the parcel. */
  | "UNCONFIRMED"
  | "REFUSED";

const TAKEN = new Set(["applied", "duplicate", "resolved"]);
const REFUSED = new Set(["conflict", "quarantined"]);
const NEEDS_THE_OTHER_SIDE = new Set(["TRANSFER", "RETURN", "MANUAL"]);

export function recordState(
  event: DeviceEvent,
  isSent: boolean,
  outcome: Outcome | null,
): RecordState {
  if (!isSent) return "WAITING";
  if (outcome === null || outcome.outcome === "received") return "SENT";
  if (REFUSED.has(outcome.outcome)) return "REFUSED";
  if (outcome.outcome === "pending") return "UNCONFIRMED";
  if (!TAKEN.has(outcome.outcome)) return "SENT";
  const isAlone =
    outcome.outcome === "applied" &&
    NEEDS_THE_OTHER_SIDE.has(event.kind) &&
    event.payload["grant_id"] === null;
  return isAlone ? "UNCONFIRMED" : "CONFIRMED";
}

const WORST_FIRST: readonly RecordState[] = [
  "REFUSED",
  "WAITING",
  "UNCONFIRMED",
  "SENT",
  "CONFIRMED",
];

/** Of several records only the worst can stand for all. */
export const worstOf = (states: readonly RecordState[]): RecordState | null =>
  WORST_FIRST.find((state) => states.includes(state)) ?? null;
