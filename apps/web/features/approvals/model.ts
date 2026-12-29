import type { Words } from "../../components/staff/words";
import {
  approvalHref,
  openingHref,
  settingRequestHref,
  staffRequestHref,
} from "../../lib/navigation/staffPaths";
import { roleLabel } from "../../lib/navigation/roles";
import { settingName } from "../settings/model";
import type { ParcelStory } from "../staff-parcel/port";
import {
  type Evidence,
  type Request,
  type RequestDetails,
  type RequestFilter,
  REQUEST_GROUPS,
  type RequestGroup,
  type RequestStatus,
} from "./port";

export function requestHref(group: RequestGroup, id: string): string {
  if (group === "settings") return settingRequestHref(id);
  if (group === "people") return staffRequestHref(id);
  return group === "places" ? openingHref(id) : approvalHref(id);
}

const NEEDS = {
  parcels: "approvals.decide",
  places: "locations.activate",
  people: "staff.approve",
  settings: "settings.manage",
} as const satisfies Record<RequestGroup, string>;

/** The requests this person can answer. Administrators answer about settings only. */
export function groupsFor(permissions: readonly string[]): readonly RequestGroup[] {
  return REQUEST_GROUPS.filter((group) => permissions.includes(NEEDS[group]));
}

export function requestTitle(
  { about, subjectId, subjectName, role }: Request,
  words: Pick<Words, "t">,
): string {
  if (about === "change_setting") {
    const name = settingName({ name: subjectId, description: subjectId }, words);
    return words.t("approvals.about.change_named", { name });
  }
  if (about === "give_role") {
    return words.t("approvals.about.give_named", {
      name: subjectName || words.t("people.unnamed"),
      role: words.t(roleLabel(role ?? "")),
    });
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
  const group = groups.find((one) => one === query.about) ?? groups[0] ?? "parcels";
  return { group, status: viewsOf(group).find((one) => one === query.show) ?? "open" };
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
  const story =
    evidence.kind === "parcel" || evidence.kind === "correction" ? evidence.story : null;
  return story !== null && lastRecordedAt(story) > askedAt;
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
  | "manyParcels"
  | "ownParcel"
  | "supportOnly"
  | "unagreed";

const NOBODY = { isMe: () => false, resolves: true };

/** Why this person cannot say yes to this request now. Null when they can. */
export function whyNotApprove(
  request: RequestDetails,
  isMine: boolean,
  now: number,
  viewer: { isMe: (id: string) => boolean; resolves: boolean } = NOBODY,
): CannotAnswer | null {
  const { status, endsAt, stillApplies, evidence } = request;
  if (status === "alone" || status === "emergency") return "unagreed";
  if (status === "lapsed" || (status === "open" && endsAt !== null && endsAt <= now)) return "over";
  if (status !== "open") return "answered";
  if (!stillApplies) return "changed";
  if (isMine) return "own";
  if (evidence.kind === "problem")
    return evidence.problem.status === "resolved" ? "answered" : null;
  if (evidence.kind === "correction") {
    const { correction, story, wait } = evidence;
    if (!viewer.resolves) return "supportOnly";
    if (viewer.isMe(correction.from.id) || viewer.isMe(correction.to.id)) return "ownParcel";
    return story ? null : wait ? "manyParcels" : "unread";
  }
  const { kind } = evidence;
  return kind === "parcel" || kind === "place" || kind === "setting" || kind === "role"
    ? null
    : kind;
}

const VIEWS = {
  parcels: ["open", "approved", "used", "declined", "lapsed"],
  places: ["open", "approved", "declined", "lapsed"],
  people: ["open", "approved", "declined", "lapsed", "alone", "emergency"],
  settings: ["open", "approved", "declined", "lapsed"],
} as const satisfies Record<RequestGroup, readonly RequestStatus[]>;

/** What requests of this kind can come to. */
export const viewsOf = (group: RequestGroup): readonly RequestStatus[] => VIEWS[group];
