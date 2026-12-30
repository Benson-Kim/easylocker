import { manyParcels, type Wait } from "../../lib/api/failure";
import type { ApiClient } from "../../lib/api/client";
import { type StaffApi, staffApi } from "../../lib/api/staffApi";
import { parcelDetails } from "../parcel-detail/adapter";
import { needsTwoPeople } from "./model";
import {
  type DeviceRecord,
  type NamedHolder,
  type OurWord,
  PROBLEM_KINDS,
  type Problem,
  type ProblemCounts,
  type ProblemDetails,
  type ProblemsPort,
  RULINGS,
  TO_CALL,
  type WhatWeWrote,
} from "./port";
import { urgentProblems } from "./urgent";

const PAGE_SIZE = 50;
const URGENT_SHOWN = 10;
const PARCELS_SHOWN = 25;
const HAND_OVER = "accept_hand_over";
const OBJECTIONS: Readonly<Record<string, Problem["objection"]>> = {
  HOLDER_OBJECTS: "holder",
  SELLER_DID_NOT_ASK: "seller",
  RECIPIENT_OBJECTS: "recipient",
};
const UNLIKE: Readonly<Record<string, Problem["unlikeCorrection"]>> = {
  CORRECTED_FROM_ANOTHER: "from",
  CORRECTED_TO_ANOTHER: "to",
};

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
    objection: OBJECTIONS[item.detail ?? ""] ?? null,
    unlikeCorrection: UNLIKE[item.detail ?? ""] ?? null,
    answer: item.answer,
    reviewerId: item.reviewer_id,
    reviewerName: item.reviewer_name,
    raisedAt: Date.parse(item.created_at),
    dueAt: instant(item.due_at),
    settled:
      item.status === "resolved"
        ? {
            ruling: RULINGS.find((one) => one === item.ruling) ?? null,
            reason: item.resolution,
            by: item.resolved_by,
            byName: item.resolved_by_name,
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

type OurWordDto = Awaited<ReturnType<StaffApi["ourWord"]>>;

export function ourWordOf({ word, may_still_change }: OurWordDto): OurWord | null {
  return (
    word && {
      giver: { kind: word.giver_kind, id: word.giver_id },
      people: word.people,
      writtenAt: Date.parse(word.written_at),
      objectUntil: Date.parse(word.object_until),
      said: word.objected,
      saidAt: instant(word.objected_at),
      isUndone: word.undone_at !== null,
      answer: word.answer,
      mayStillChange: may_still_change,
    }
  );
}

type CountDto = Awaited<ReturnType<StaffApi["problemCounts"]>>["items"][number];

function countsOf(items: readonly CountDto[]): ProblemCounts {
  const sum = (lines: readonly CountDto[], of: "count" | "overdue" | "mine") =>
    lines.reduce((total, line) => total + line[of], 0);
  const being = (status: string) =>
    sum(
      items.filter((line) => line.status === status),
      "count",
    );
  return {
    open: being("open"),
    in_review: being("in_review"),
    escalated: being("escalated"),
    overdue: sum(items, "overdue"),
    mine: sum(items, "mine"),
  };
}

export interface ProblemReader {
  personId: string;
  organisationId: string;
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

  /** The task does not name the correction, so it is the newest one in the parcel's history. */
  async function whatWeWrote(correctionId: string, signal: AbortSignal): Promise<WhatWeWrote> {
    const [found, agreed] = await Promise.all([
      staff.correction(correctionId, signal),
      beside(
        reader.seesApprovals,
        () => staff.approvals({ status: "used", kind: "correct_holder", limit: PAGE_SIZE }, signal),
        signal,
      ),
    ]);
    const request = agreed?.items.find((one) => one.subject_id === correctionId);
    const riderIds = [
      { kind: found.from_kind, id: found.from_id },
      { kind: found.to_kind, id: found.to_id },
    ].flatMap(({ kind, id }) => (kind === "RIDER" ? [id] : []));
    const riders = await beside(
      riderIds.length > 0,
      async () => {
        const { ridersOf } = await import("../holders/riders");
        return ridersOf(api, reader.organisationId, signal);
      },
      signal,
    );
    const people = [
      ...(request
        ? [
            { id: request.requested_by, name: request.requested_by_name },
            { id: request.decided_by, name: request.decided_by_name },
          ]
        : []),
      { id: found.written_by, name: null },
      { id: found.applied_by, name: null },
    ].flatMap(({ id, name }) => (id === null ? [] : [{ id, name }]));
    return {
      from: { kind: found.from_kind, id: found.from_id },
      to: { kind: found.to_kind, id: found.to_id },
      names: Object.fromEntries(
        [
          ...found.holders.map(({ id, name, area }) => ({
            id,
            name,
            detail: area,
            phoneEnd: null,
          })),
          ...(riders ?? []).filter(({ id }) => riderIds.includes(id)),
        ].map((one) => [one.id, one]),
      ),
      happenedAt: Date.parse(found.happened_at),
      evidence: found.evidence,
      people: people.filter(({ id }, at) => people.findIndex((one) => one.id === id) === at),
      approvalId: request?.id ?? null,
    };
  }

  return {
    list: async ({ status, kind, whose }, cursor, signal) => {
      const isStart = status === "open" && kind === null && whose === "anyone" && cursor === null;
      const [page, urgent, counted] = await Promise.all([
        staff.problems(
          {
            ...{ status, limit: PAGE_SIZE, cursor },
            sort: status === "resolved" ? "newest" : "due",
            ...(kind ? { kind } : {}),
            ...(whose === "me" ? { reviewer_id: reader.personId } : {}),
            ...(whose === "nobody" ? { nobody_on_it: true } : {}),
          },
          signal,
        ),
        beside(isStart, () => urgentProblems(staff, URGENT_SHOWN, signal), signal),
        beside(cursor === null, () => staff.problemCounts(signal), signal),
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
        ...(cursor === null ? { counts: counted && countsOf(counted.items) } : {}),
        nextCursor: page.next_cursor,
      };
    },
    load: async (id, signal) => {
      const found = await staff.problem(id, signal);
      const { parcel_id: parcelId, device_id: deviceId } = found;
      const records = found.events.map(recordOf);
      const problem = problemOf(found);
      let wait: Wait | null = null;
      const isRecipients = problem.objection === "recipient" && parcelId !== null;
      const [second, parcel, device, word] = await Promise.all([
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
        beside(isRecipients, () => staff.ourWord(parcelId ?? "", signal), signal),
      ]);
      const correctionId =
        problem.objection === "holder"
          ? (parcel?.handoffs
              .map((one) => one.correction_id)
              .filter((one) => one !== null)
              .at(-1) ?? null)
          : (word?.word?.correction_id ?? null);
      const wrote = await beside(
        correctionId !== null,
        () => whatWeWrote(correctionId ?? "", signal),
        signal,
      );
      return {
        ...problem,
        second,
        wrote: wrote && word?.word ? { ...wrote, people: word.word.people } : wrote,
        ourWord: word && ourWordOf(word),
        notes: found.notes.map((one) => ({
          kind: one.kind,
          text: one.text,
          byName: one.by_name,
          toName: one.to_name,
          at: Date.parse(one.created_at),
        })),
        asOf: Date.parse(found.as_of),
        records,
        wait,
        parcel: parcel && {
          id: parcel.id,
          trackingNumber: parcel.tracking_number,
          status: parcel.status,
          lastHandoff: parcelDetails(parcel).handoffs.at(-1) ?? null,
          askedBack: parcelDetails(parcel).askedBack,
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
    colleagues: async (signal) => (await staff.whoCanTake(signal)).items,
    handOver: ({ id, version, to, note }, key) =>
      staff.handOverProblem(id, { version, to_person: to, note }, key),
    putDown: ({ id, version, note }, key) => staff.putDownProblem(id, { version, note }, key),
    settle: ({ id, version, ruling, reason, approvalId, answer }, key) =>
      staff.settleProblem(
        id,
        {
          version,
          ruling,
          resolution: reason,
          ...(approvalId === null ? {} : { approval_id: approvalId }),
          ...(answer ? { answer } : {}),
        },
        key,
      ),
    askSecond: ({ problemId, reason }, key) =>
      staff.askApproval({ kind: HAND_OVER, subject_id: problemId, reason }, key),
    closeGap: ({ deviceId, first, last, reason }, key) =>
      staff.closeGap(deviceId, { first_missing: first, last_missing: last, reason }, key),
  };
}
