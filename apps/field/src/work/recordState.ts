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

/** The words of the server, in capitals as it sends them. */
const TAKEN = new Set(["APPLIED", "DUPLICATE", "RESOLVED"]);
const REFUSED = new Set(["CONFLICT", "QUARANTINED"]);
const NEEDS_THE_OTHER_SIDE = new Set(["TRANSFER", "RETURN", "MANUAL"]);

export function recordState(
  event: DeviceEvent,
  isSent: boolean,
  outcome: Outcome | null,
): RecordState {
  if (!isSent) return "WAITING";
  const said = outcome?.outcome.toUpperCase() ?? "RECEIVED";
  if (REFUSED.has(said)) return "REFUSED";
  if (said === "PENDING") return "UNCONFIRMED";
  if (!TAKEN.has(said)) return "SENT";
  const isAlone =
    said === "APPLIED" &&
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
