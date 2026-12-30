import type { DeviceEvent } from "../offline/wire/deviceEvent";
import type { Became, Outcome } from "./outcomes";
import { meaningOf } from "./words";

export type RecordState =
  /** On this phone only. */
  | "WAITING"
  /** The server has it. It has not said, or not in a word this app knows, what became of it. */
  | "SENT"
  | "CONFIRMED"
  /** The other side has not recorded it, so the rider still answers for the parcel. */
  | "UNCONFIRMED"
  | "REFUSED"
  /** A person looked at it. What they decided is said by where the parcel is on record now. */
  | "DECIDED";

const NEEDS_THE_OTHER_SIDE = new Set(["TRANSFER", "RETURN", "MANUAL"]);

/**
 * The first word, from the answer to the batch. DUPLICATE says only that the server had it before:
 * the phone may have missed that it was refused then.
 */
const AT_FIRST: Readonly<Record<Became, RecordState>> = {
  RECEIVED: "SENT",
  APPLIED: "CONFIRMED",
  DUPLICATE: "SENT",
  PENDING: "UNCONFIRMED",
  CONFLICT: "REFUSED",
  QUARANTINED: "REFUSED",
  RESOLVED: "SENT",
};

/** After asking, DUPLICATE says that the other side had recorded the same hand-off. */
const WHEN_ASKED: Readonly<Record<Became, RecordState>> = {
  ...AT_FIRST,
  DUPLICATE: "CONFIRMED",
  RESOLVED: "DECIDED",
};

export function recordState(
  event: Pick<DeviceEvent, "kind"> & { readonly payload: { readonly grant_id?: unknown } },
  isSent: boolean,
  outcome: Outcome | null,
): RecordState {
  if (!isSent) return "WAITING";
  if (outcome === null) return "SENT";
  const { outcome: said, later } = outcome;
  const state = meaningOf(later === undefined ? AT_FIRST : WHEN_ASKED, said, "SENT");
  if (state !== "CONFIRMED") return state;
  if (later !== undefined) return later.awaitsOtherSide ? "UNCONFIRMED" : "CONFIRMED";
  const isAlone = NEEDS_THE_OTHER_SIDE.has(event.kind) && event.payload.grant_id === null;
  return isAlone ? "UNCONFIRMED" : "CONFIRMED";
}

/** Whether nothing more is to come about it, unless a person changes it. */
const SETTLED: Readonly<Record<RecordState, boolean>> = {
  WAITING: false,
  SENT: false,
  UNCONFIRMED: false,
  REFUSED: false,
  CONFIRMED: true,
  DECIDED: true,
};
export const isSettled = (state: RecordState) => SETTLED[state];

const WORST_FIRST: readonly RecordState[] = [
  "REFUSED",
  "WAITING",
  "UNCONFIRMED",
  "SENT",
  "DECIDED",
  "CONFIRMED",
];

/** Of several records only the worst can stand for all. */
export const worstOf = (states: readonly RecordState[]): RecordState | null =>
  WORST_FIRST.find((state) => states.includes(state)) ?? null;
