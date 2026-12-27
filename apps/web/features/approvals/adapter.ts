import { parseTrackingNumber } from "@easylocker/rules";

import type { ApiClient } from "../../lib/api/client";
import { type StaffApi, staffApi } from "../../lib/api/staffApi";
import type { ProblemsPort } from "../problems/port";
import { parcelStory, type StoryReader } from "../staff-parcel/adapter";
import type { ApprovalsPort, Evidence, PlaceFacts, Request } from "./port";

const PAGE_SIZE = 50;
const ABOUT = ["extra_code", "take_custody", "accept_hand_over"] as const;

type ApprovalDto = Awaited<ReturnType<StaffApi["approvals"]>>["items"][number];
type OpeningDto = Awaited<ReturnType<StaffApi["openings"]>>["items"][number];

const instant = (value: string | null) => (value === null ? null : Date.parse(value));

function fromApproval(item: ApprovalDto): Request {
  return {
    id: item.id,
    version: item.version,
    about: ABOUT.find((one) => one === item.kind) ?? "unknownStep",
    subjectId: item.subject_id,
    subjectName: null,
    reason: item.reason,
    status: item.status,
    askedBy: item.requested_by,
    askedAt: Date.parse(item.created_at),
    endsAt: Date.parse(item.expires_at),
    answeredBy: item.decided_by,
    answeredAt: instant(item.decided_at),
    usedAt: instant(item.used_at),
    stillApplies: true,
    missing: [],
  };
}

function fromOpening(item: OpeningDto): Request {
  return {
    id: item.id,
    version: item.version,
    about: "open_place",
    subjectId: item.location_id,
    subjectName: item.location_name,
    reason: item.reason,
    status: item.status,
    askedBy: item.requested_by,
    askedAt: Date.parse(item.created_at),
    endsAt: null,
    answeredBy: item.decided_by,
    answeredAt: instant(item.decided_at),
    usedAt: null,
    stillApplies: item.status !== "open" || item.still_applies,
    missing: item.waived,
  };
}

const NUMBER = /\d(?:[ \u00a0-]?\d){12}/g;

/** The parcel numbers somebody wrote in a reason. */
export function parcelNumbersIn(text: string): string[] {
  const found = (text.match(NUMBER) ?? []).flatMap((one) => parseTrackingNumber(one) ?? []);
  return [...new Set(found)];
}

export function approvalsAdapter(
  api: ApiClient,
  reader: StoryReader,
  problems: Pick<ProblemsPort, "load">,
): ApprovalsPort {
  const staff = staffApi(api);
  const orNull = <Value>(asked: Promise<Value>, signal: AbortSignal) =>
    asked.catch(() => {
      signal.throwIfAborted();
      return null;
    });

  async function parcelOfCode(
    { reason, subjectId }: Request,
    signal: AbortSignal,
  ): Promise<Evidence> {
    const numbers = parcelNumbersIn(reason);
    if (numbers.length !== 1) return { kind: "notNamed" };
    const found = await orNull(api.parcels({ search: numbers[0] ?? "", limit: 1 }, signal), signal);
    if (!found) return { kind: "unread" };
    const [parcel] = found.items;
    if (!parcel) return { kind: "otherParcel" };
    const story = await orNull(parcelStory(api, reader, parcel.id, signal), signal);
    if (!story?.codes) return { kind: "unread" };
    return story.codes.items.some(({ id }) => id === subjectId)
      ? { kind: "parcel", story }
      : { kind: "otherParcel" };
  }

  async function problemOfRequest({ subjectId }: Request, signal: AbortSignal): Promise<Evidence> {
    const problem = await orNull(problems.load(subjectId, signal), signal);
    if (!problem) return { kind: "unread" };
    const story = problem.parcelId
      ? await orNull(parcelStory(api, reader, problem.parcelId, signal), signal)
      : null;
    return { kind: "problem", problem, story };
  }

  async function placeFacts(placeId: string, signal: AbortSignal): Promise<Evidence> {
    const [place, hours, terms] = await Promise.all([
      orNull(staff.place(placeId, signal), signal),
      orNull(staff.openingHours(placeId, signal), signal),
      orNull(staff.terms(placeId, signal), signal),
    ]);
    if (!place) return { kind: "unread" };
    const facts: PlaceFacts = {
      id: place.id,
      name: place.name,
      kind: place.kind,
      status: place.status,
      address: place.address,
      area: place.area,
      landmark: place.landmark,
      hours:
        hours && hours.schedule.weekly.map(({ weekday, hours: open }) => ({ weekday, ...open })),
      terms: terms && {
        maxParcels: terms.agreed.max_parcels,
        maxDays: terms.agreed.max_hold_days,
      },
    };
    return { kind: "place", place: facts };
  }

  async function evidenceFor(request: Request, signal: AbortSignal): Promise<Evidence> {
    if (request.about === "open_place") return placeFacts(request.subjectId, signal);
    if (request.about === "unknownStep") return { kind: "notShown" };
    if (request.about === "accept_hand_over") return problemOfRequest(request, signal);
    if (request.about === "extra_code") return parcelOfCode(request, signal);
    const story = await orNull(parcelStory(api, reader, request.subjectId, signal), signal);
    return story ? { kind: "parcel", story } : { kind: "unread" };
  }

  return {
    list: async ({ group, status }, cursor, signal) => {
      const query = { status, limit: PAGE_SIZE, cursor };
      const page =
        group === "places"
          ? await staff.openings(query, signal).then((one) => ({
              ...one,
              items: one.items.map(fromOpening),
            }))
          : await staff.approvals(query, signal).then((one) => ({
              ...one,
              items: one.items.map(fromApproval),
            }));
      return { asOf: Date.parse(page.as_of), requests: page.items, nextCursor: page.next_cursor };
    },
    load: async (group, id, signal) => {
      const [request, asOf] =
        group === "places"
          ? await staff.opening(id, signal).then((one) => [fromOpening(one), one.as_of] as const)
          : await staff.approval(id, signal).then((one) => [fromApproval(one), one.as_of] as const);
      return { ...request, asOf: Date.parse(asOf), evidence: await evidenceFor(request, signal) };
    },
    approve: (group, { id, version }, key) =>
      group === "places"
        ? staff.approveOpening(id, { version }, key)
        : staff.approve(id, { version }, key),
    decline: (group, { id, version }, key) =>
      group === "places"
        ? staff.declineOpening(id, { version }, key)
        : staff.decline(id, { version }, key),
  };
}
