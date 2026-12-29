import { manyParcels, type Wait } from "../../lib/api/failure";
import type { ApiClient } from "../../lib/api/client";
import { type StaffApi, staffApi } from "../../lib/api/staffApi";
import { parcelDetails } from "../parcel-detail/adapter";
import { needsTwoPeople } from "./model";
import {
  type DeviceRecord,
  type NamedHolder,
  PROBLEM_KINDS,
  type Problem,
  type ProblemDetails,
  type ProblemsPort,
  RULINGS,
  TO_CALL,
} from "./port";
import { urgentProblems } from "./urgent";

const PAGE_SIZE = 50;
const URGENT_SHOWN = 10;
const PARCELS_SHOWN = 25;
const HAND_OVER = "accept_hand_over";

type ProblemDto = Awaited<ReturnType<StaffApi["problems"]>>["items"][number];
type RecordDto = Awaited<ReturnType<StaffApi["problem"]>>["events"][number];
type Facts = Readonly<Record<string, unknown>>;

const instant = (value: string | null) => (value === null ? null : Date.parse(value));
const isRecord = (value: unknown): value is Facts => typeof value === "object" && value !== null;
const isHolder = (value: unknown): value is NamedHolder =>
  isRecord(value) && typeof value.kind === "string" && typeof value.id === "string";
const numberIn = (value: unknown) => (typeof value === "number" ? value : null);

export function problemOf(item: ProblemDto): Problem {
  const { first_missing: first, last_missing: last } = item;
  return {
    id: item.id,
    version: item.version,
    kind: PROBLEM_KINDS.find((one) => one === item.kind) ?? "unknown",
    status: item.status,
    parcelId: item.parcel_id,
    deviceId: item.device_id,
    missing: first !== null && last !== null ? { first, last } : null,
    personId: item.person_id,
    reviewerId: item.reviewer_id,
    raisedAt: Date.parse(item.created_at),
    dueAt: instant(item.due_at),
    settled:
      item.status === "resolved"
        ? {
            ruling: RULINGS.find((one) => one === item.ruling) ?? null,
            reason: item.resolution,
            by: item.resolved_by,
            at: instant(item.resolved_at),
          }
        : null,
  };
}

/** What a device said has no fixed shape once it is refused, so each fact is checked. */
function movementIn(facts: Facts | null): DeviceRecord["movement"] {
  if (!facts || !isHolder(facts.from_holder) || !isHolder(facts.to_holder)) return null;
  const evidence = Array.isArray(facts.evidence_refs) ? (facts.evidence_refs as unknown[]) : [];
  return {
    from: facts.from_holder,
    to: facts.to_holder,
    hasCode: typeof facts.grant_id === "string",
    distanceM: numberIn(facts.distance_to_place_m),
    photos: evidence.filter((one) => isRecord(one) && one.kind === "PHOTO").length,
    paperTime: numberIn(facts.stated_at_ms),
  };
}

function recordOf(event: RecordDto): DeviceRecord {
  const facts = isRecord(event.facts) ? event.facts : null;
  return {
    id: event.id,
    deviceId: event.device_id,
    number: event.sequence,
    kind: event.kind,
    state: event.state,
    flags: event.flags,
    deviceTime: instant(event.occurred_at),
    receivedAt: Date.parse(event.received_at),
    movement: movementIn(facts),
    said: facts && JSON.stringify(facts, null, 2),
  };
}

export interface ProblemReader {
  seesParcels: boolean;
  seesDevices: boolean;
  seesApprovals: boolean;
}

export function problemsAdapter(api: ApiClient, reader: ProblemReader): ProblemsPort {
  const staff = staffApi(api);
  /** What stands beside the problem. The problem itself is shown without it too. */
  const beside = <Value>(isAsked: boolean, ask: () => Promise<Value>, signal: AbortSignal) =>
    isAsked
      ? ask().catch(() => {
          signal.throwIfAborted();
          return null;
        })
      : Promise.resolve(null);

  /** What two people said about one problem. Only what can still be used counts. */
  async function secondFor(
    problem: Pick<ProblemDetails, "id" | "kind" | "records" | "status">,
    signal: AbortSignal,
  ): Promise<ProblemDetails["second"]> {
    if (!reader.seesApprovals || problem.status === "resolved" || !needsTwoPeople(problem))
      return null;
    for (const status of ["approved", "open"] as const) {
      const page = await staff.approvals({ status, kind: HAND_OVER, limit: PAGE_SIZE }, signal);
      const now = Date.parse(page.as_of);
      const found = page.items.find(
        (one) => one.subject_id === problem.id && Date.parse(one.expires_at) > now,
      );
      if (found) return { id: found.id, isApproved: status === "approved" };
    }
    return null;
  }

  return {
    list: async ({ status, kind }, cursor, signal) => {
      const isStart = status === "open" && kind === null && cursor === null;
      const [page, urgent] = await Promise.all([
        staff.problems(
          {
            ...{ status, limit: PAGE_SIZE, cursor },
            sort: status === "resolved" ? "newest" : "oldest",
            ...(kind ? { kind } : {}),
          },
          signal,
        ),
        beside(isStart, () => urgentProblems(staff, URGENT_SHOWN, signal), signal),
      ]);
      return {
        asOf: Date.parse(page.as_of),
        problems: page.items.map(problemOf),
        ...(isStart
          ? {
              urgent: urgent && {
                problems: urgent.items.map(problemOf),
                hasMore: urgent.next_cursor !== null,
              },
            }
          : {}),
        nextCursor: page.next_cursor,
      };
    },
    load: async (id, signal) => {
      const found = await staff.problem(id, signal);
      const { parcel_id: parcelId, device_id: deviceId } = found;
      const records = found.events.map(recordOf);
      const problem = problemOf(found);
      let wait: Wait | null = null;
      const [second, parcel, device] = await Promise.all([
        beside(true, () => secondFor({ ...problem, records }, signal), signal),
        beside(
          reader.seesParcels && parcelId !== null,
          () =>
            api.parcel(parcelId ?? "", signal).catch((error: unknown) => {
              wait = manyParcels(error);
              throw error;
            }),
          signal,
        ),
        beside(
          reader.seesDevices && deviceId !== null,
          () => staff.device(deviceId ?? "", signal),
          signal,
        ),
      ]);
      return {
        ...problem,
        second,
        asOf: Date.parse(found.as_of),
        records,
        wait,
        parcel: parcel && {
          id: parcel.id,
          trackingNumber: parcel.tracking_number,
          status: parcel.status,
          lastHandoff: parcelDetails(parcel).handoffs.at(-1) ?? null,
        },
        device: device && {
          id: device.id,
          status: device.status,
          userId: device.user_id,
          lastHeardAt: instant(device.last_contact_at),
          completeThrough: device.acknowledged_through,
          lastNumber: device.last_sequence,
        },
        placeNames: Object.fromEntries(
          found.holders.flatMap(({ id: holder, name }) => (name ? [[holder, name]] : [])),
        ),
      };
    },
    whomToCall: async (id, signal) => {
      const { calls } = await staff.whomToCall(id, signal);
      return calls.flatMap(({ who, name, phone }) =>
        TO_CALL.includes(who) ? [{ who, name, phone }] : [],
      );
    },
    parcelsOf: async (personId, signal) => {
      const page = await api.parcels({ held_by_rider: personId, limit: PARCELS_SHOWN }, signal);
      return {
        parcels: page.items.map(({ id, tracking_number: trackingNumber, status }) => ({
          ...{ id, trackingNumber, status },
        })),
        hasMore: page.next_cursor !== null,
      };
    },
    take: ({ id, version }, key) => staff.takeProblem(id, { version }, key),
    passUp: ({ id, version }, key) => staff.passUpProblem(id, { version }, key),
    settle: ({ id, version, ruling, reason, approvalId }, key) =>
      staff.settleProblem(
        id,
        {
          version,
          ruling,
          resolution: reason,
          ...(approvalId === null ? {} : { approval_id: approvalId }),
        },
        key,
      ),
    askSecond: ({ problemId, reason }, key) =>
      staff.askApproval({ kind: HAND_OVER, subject_id: problemId, reason }, key),
    closeGap: ({ deviceId, first, last, reason }, key) =>
      staff.closeGap(deviceId, { first_missing: first, last_missing: last, reason }, key),
  };
}
