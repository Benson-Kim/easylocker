import type { ParcelStory } from "../staff-parcel/port";
import {
  type Evidence,
  type Request,
  type RequestDetails,
  type RequestFilter,
  type RequestGroup,
  REQUEST_STATUSES,
} from "./port";

export function requestHref(group: RequestGroup, id: string): string {
  const name = encodeURIComponent(id);
  return group === "places" ? `/approvals/opening/${name}` : `/approvals/${name}`;
}

/** The values come from the address bar, so anything unexpected falls back. */
export function requestFilterFrom(
  query: { show?: unknown; about?: unknown },
  mayOpenPlaces: boolean,
): RequestFilter {
  return {
    group: query.about === "places" && mayOpenPlaces ? "places" : "parcels",
    status: REQUEST_STATUSES.find((one) => one === query.show) ?? "open",
  };
}

export function requestsHref({ group, status }: RequestFilter): string {
  const query = new URLSearchParams();
  if (group !== "parcels") query.set("about", group);
  if (status !== "open") query.set("show", status);
  const text = query.toString();
  return text ? `/approvals?${text}` : "/approvals";
}

/** Those that wait longest come first when the whole list is here, and those over come last. */
export function inOrder(requests: readonly Request[], isWhole: boolean): readonly Request[] {
  if (!isWhole) return requests;
  const isOver = ({ status, stillApplies }: Request) =>
    status === "lapsed" || !stillApplies ? 1 : 0;
  return [...requests].sort((a, b) => isOver(a) - isOver(b) || a.askedAt - b.askedAt);
}

function lastRecordedAt({ parcel, problems }: ParcelStory): number {
  const heard = parcel.handoffs.map(({ recordedAt }) => recordedAt);
  const raised = (problems ?? []).map(({ raisedAt }) => raisedAt);
  return Math.max(0, ...heard, ...raised);
}

/** Whether the parcel has a record the asker cannot have seen. */
export function hasMovedSince({ askedAt }: Request, evidence: Evidence): boolean {
  return evidence.kind === "parcel" && lastRecordedAt(evidence.story) > askedAt;
}

export type CannotAnswer =
  "answered" | "over" | "changed" | "own" | "otherParcel" | "notNamed" | "notShown" | "unread";

/** Why this person cannot say yes to this request now. Null when they can. */
export function whyNotApprove(
  request: RequestDetails,
  isMine: boolean,
  now: number,
): CannotAnswer | null {
  const { status, endsAt, stillApplies, evidence } = request;
  if (status === "lapsed" || (status === "open" && endsAt !== null && endsAt <= now)) return "over";
  if (status !== "open") return "answered";
  if (!stillApplies) return "changed";
  if (isMine) return "own";
  if (evidence.kind === "problem")
    return evidence.problem.status === "resolved" ? "answered" : null;
  if (evidence.kind === "parcel" || evidence.kind === "place") return null;
  return evidence.kind;
}
