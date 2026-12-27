import type { Words } from "../../components/staff/words";
import { approvalHref, openingHref, settingRequestHref } from "../../lib/navigation/staffPaths";
import { settingName } from "../settings/model";
import type { ParcelStory } from "../staff-parcel/port";
import {
  type Evidence,
  type Request,
  type RequestDetails,
  type RequestFilter,
  REQUEST_GROUPS,
  type RequestGroup,
  REQUEST_STATUSES,
} from "./port";

export function requestHref(group: RequestGroup, id: string): string {
  if (group === "settings") return settingRequestHref(id);
  return group === "places" ? openingHref(id) : approvalHref(id);
}

const NEEDS = {
  parcels: "approvals.decide",
  places: "locations.activate",
  settings: "settings.manage",
} as const satisfies Record<RequestGroup, string>;

/** The requests this person can answer. Administrators answer about settings only. */
export function groupsFor(permissions: readonly string[]): readonly RequestGroup[] {
  return REQUEST_GROUPS.filter((group) => permissions.includes(NEEDS[group]));
}

export function requestTitle(
  { about, subjectId, subjectName }: Request,
  words: Pick<Words, "t">,
): string {
  if (about === "change_setting") {
    const name = settingName({ name: subjectId, description: subjectId }, words);
    return words.t("approvals.about.change_named", { name });
  }
  return subjectName === null
    ? words.t(`approvals.about.${about}`)
    : words.t("approvals.about.open_named", { name: subjectName });
}

/** The values come from the address bar, so anything unexpected falls back. */
export function requestFilterFrom(
  query: { show?: unknown; about?: unknown },
  groups: readonly RequestGroup[],
): RequestFilter {
  return {
    group: groups.find((one) => one === query.about) ?? groups[0] ?? "parcels",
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
  | "answered"
  | "over"
  | "changed"
  | "own"
  | "otherParcel"
  | "notNamed"
  | "notShown"
  | "unread"
  | "manyParcels";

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
  if (evidence.kind === "parcel" || evidence.kind === "place" || evidence.kind === "setting")
    return null;
  return evidence.kind;
}
