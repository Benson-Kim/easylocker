import type { StopReason } from "./offline/standing";
import type { FieldStart } from "./offline/startField";
import type { FieldStatus } from "./offline/statusFeed";

type Unready = Exclude<FieldStart, { readonly state: "READY" }>;

export type StartNotice =
  | { readonly page: "PAIR" }
  | { readonly page: "KEY_LOST"; readonly unsent: number | null }
  | { readonly page: "STORE_LOCKED"; readonly deviceId: string | null };

/** What a phone that cannot record shows. None of the pages blames the rider. */
export function startNotice(start: Unready): StartNotice {
  switch (start.state) {
    case "NOT_PAIRED":
      return { page: "PAIR" };
    case "PAIR_AGAIN":
      return { page: "KEY_LOST", unsent: start.unsentEvents };
    case "STORE_LOCKED":
      return { page: "STORE_LOCKED", deviceId: start.previous?.deviceId ?? null };
  }
}

export type RunningNotice =
  | { readonly page: "STOPPED"; readonly why: "COPY" | "REVOKED" | "DAMAGED" }
  /** Another phone was paired before, so a person has to approve this one. */
  | { readonly page: "WAITS_FOR_APPROVAL" };

const stops: Readonly<Record<StopReason, "COPY" | "REVOKED">> = {
  REVOKED: "REVOKED",
  SERVER_KNOWS_MORE: "COPY",
  SERVER_HOLDS_ANOTHER_EVENT: "COPY",
};

/** What stands in the way of a paired phone, or null when it can work. */
export function runningNotice(
  status: Pick<FieldStatus, "stopped" | "log" | "deviceStatus" | "isCurrent">,
): RunningNotice | null {
  if (status.stopped !== null) return { page: "STOPPED", why: stops[status.stopped] };
  if (status.log.state === "DAMAGED") return { page: "STOPPED", why: "DAMAGED" };
  if (status.isCurrent && status.deviceStatus === "REGISTERED")
    return { page: "WAITS_FOR_APPROVAL" };
  return null;
}
