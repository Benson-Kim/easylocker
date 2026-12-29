import { parseTrackingNumber } from "@easylocker/rules";

import type { ApiClient } from "../../lib/api/client";
import { type PageQuery, type StaffApi, staffApi } from "../../lib/api/staffApi";
import { ApiFailure, manyParcels } from "../../lib/api/failure";
import type { Choice } from "../holders/port";
import { ridersOf } from "../holders/riders";
import type { ProblemsPort } from "../problems/port";
import { parcelStory, type StoryReader } from "../staff-parcel/adapter";
import type {
  ApprovalsPort,
  CorrectionStep,
  Evidence,
  PlaceFacts,
  Request,
  RequestDetails,
  RequestPage,
  SettingFacts,
} from "./port";

const PAGE_SIZE = 50;
const ABOUT = ["extra_code", "take_custody", "accept_hand_over", "correct_holder"] as const;
const MOST = 100;
const LATELY = 30 * 24 * 60 * 60_000;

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
    role: null,
    askedBy: item.requested_by,
    askedByName: item.requested_by_name,
    askedAt: Date.parse(item.created_at),
    endsAt: Date.parse(item.expires_at),
    answeredBy: item.decided_by,
    answeredByName: item.decided_by_name,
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
    role: null,
    askedBy: item.requested_by,
    askedByName: null,
    askedAt: Date.parse(item.created_at),
    endsAt: null,
    answeredBy: item.decided_by,
    answeredByName: null,
    answeredAt: instant(item.decided_at),
    usedAt: null,
    stillApplies: item.status !== "open" || item.still_applies,
    missing: item.waived,
  };
}

type SettingAskedDto = Awaited<ReturnType<StaffApi["settingRequests"]>>["items"][number];

function fromSetting(item: SettingAskedDto): Request {
  return {
    id: item.id,
    version: item.version,
    about: "change_setting",
    subjectId: item.name,
    subjectName: null,
    reason: item.reason,
    status: item.status,
    role: null,
    askedBy: item.requested_by,
    askedByName: item.requested_by_name,
    askedAt: Date.parse(item.created_at),
    endsAt: Date.parse(item.expires_at),
    answeredBy: item.decided_by,
    answeredByName: item.decided_by_name,
    answeredAt: instant(item.decided_at),
    usedAt: null,
    stillApplies: true,
    missing: [],
  };
}

const NUMBER = /\d(?:[ \u00a0-]?\d){12}/g;

type StaffAskedDto = Awaited<ReturnType<StaffApi["staffRequests"]>>["items"][number];

function fromStaff(item: StaffAskedDto): Request {
  const isRecord = item.status === "alone" || item.status === "emergency";
  return {
    id: item.id,
    version: item.version,
    about: "give_role",
    subjectId: item.id,
    subjectName: item.full_name,
    reason: item.reason,
    status: item.status,
    role: item.role,
    askedBy: item.requested_by,
    askedByName: item.requested_by_name,
    askedAt: Date.parse(item.created_at),
    endsAt: isRecord ? null : Date.parse(item.expires_at),
    answeredBy: item.decided_by,
    answeredByName: item.decided_by_name,
    answeredAt: instant(item.decided_at),
    usedAt: null,
    stillApplies: true,
    missing: [],
  };
}

function roleEvidence(item: StaffAskedDto): Evidence {
  const { present_roles: before, member_id: memberId, role } = item;
  const replaced = before.length <= 1 ? [role] : null;
  return {
    kind: "role",
    role: {
      name: item.full_name,
      phone: item.phone,
      before,
      after: item.status !== "open" ? before : memberId === null ? [...before, role] : replaced,
      isNew: before.length === 0,
    },
  };
}

type RequestQuery = PageQuery & { status: string };

const paged = (
  page: { as_of: string; next_cursor: string | null },
  requests: readonly Request[],
): RequestPage => ({ asOf: Date.parse(page.as_of), requests, nextCursor: page.next_cursor });

/** The parcel numbers somebody wrote in a reason. */
export function parcelNumbersIn(text: string): string[] {
  const found = (text.match(NUMBER) ?? []).flatMap((one) => parseTrackingNumber(one) ?? []);
  return [...new Set(found)];
}

export function approvalsAdapter(
  api: ApiClient,
  reader: StoryReader,
  problems: Pick<ProblemsPort, "load">,
  { seesStaff, organisationId }: { seesStaff: boolean; organisationId: string },
): ApprovalsPort {
  const staff = staffApi(api);
  const names = new Map<string, Promise<string | null>>();
  const nameOf = (id: string | null) => {
    if (id === null || !seesStaff) return null;
    const found =
      names.get(id) ??
      staff.staffPerson(id, new AbortController().signal).then(
        ({ full_name }) => full_name,
        () => {
          names.delete(id);
          return null;
        },
      );
    names.set(id, found);
    return found;
  };
  /** The second person has to know who asks, and a request to open a place names only an id. */
  const named = async <Asked extends Request>(request: Asked): Promise<Asked> => {
    const [askedByName, answeredByName] = await Promise.all([
      request.askedByName ?? nameOf(request.askedBy),
      request.answeredByName ?? nameOf(request.answeredBy),
    ]);
    return { ...request, askedByName, answeredByName };
  };
  const orNull = <Value>(asked: Promise<Value>, signal: AbortSignal) =>
    asked.catch((error: unknown) => {
      signal.throwIfAborted();
      if (manyParcels(error)) throw error;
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
    if (problem.wait) return { kind: "manyParcels", ...problem.wait };
    const story = problem.parcelId
      ? await orNull(parcelStory(api, reader, problem.parcelId, signal), signal)
      : null;
    return { kind: "problem", problem, story };
  }

  async function ridersByName(ids: readonly string[], signal: AbortSignal): Promise<Choice[]> {
    if (ids.length === 0) return [];
    const riders = await orNull(ridersOf(api, organisationId, signal), signal);
    return riders?.filter(({ id }) => ids.includes(id)) ?? [];
  }

  /** How often this colleague moved a parcel to somebody else by their word. */
  async function askedLately({ askedBy }: Request, now: number, signal: AbortSignal) {
    const page = await orNull(
      staff.approvals({ kind: "correct_holder", limit: MOST }, signal),
      signal,
    );
    return (
      page?.items.filter(
        (one) => one.requested_by === askedBy && now - Date.parse(one.created_at) < LATELY,
      ).length ?? null
    );
  }

  async function correctionOf(request: Request, signal: AbortSignal): Promise<Evidence> {
    const found = await orNull(staff.correction(request.subjectId, signal), signal);
    if (!found) return { kind: "unread" };
    const from = { kind: found.from_kind, id: found.from_id };
    const to = { kind: found.to_kind, id: found.to_id };
    const riders = [from, to].filter(({ kind }) => kind === "RIDER").map(({ id }) => id);
    let wait: ReturnType<typeof manyParcels> = null;
    const [story, named, lately] = await Promise.all([
      parcelStory(api, reader, found.parcel_id, signal).catch((error: unknown) => {
        signal.throwIfAborted();
        wait = manyParcels(error);
        return null;
      }),
      ridersByName(riders, signal),
      askedLately(request, Date.parse(found.as_of), signal),
    ]);
    const places = found.holders.map(({ id, name, area }) => ({
      ...{ id, name, detail: area, phoneEnd: null },
    }));
    return {
      kind: "correction",
      story,
      wait,
      correction: {
        ...{ id: found.id, version: found.version, from, to },
        names: Object.fromEntries([...places, ...named].map((one) => [one.id, one])),
        happenedAt: Date.parse(found.happened_at),
        evidence: found.evidence,
        hasAskedBuyer: found.recipient_agrees,
        isMade: found.applied_at !== null,
        takerHasNoPhone: found.taker_has_no_device,
        askedLately: lately,
      },
    };
  }

  /** The agreement stands, whatever becomes of the record. So the words have to say both. */
  const correct = (approvalId: string, { id, version }: CorrectionStep, key: string) =>
    staff.applyCorrection(id, { version, approval_id: approvalId }, key).catch((error: unknown) => {
      const renamed = {
        movement_refused: "correction_refused",
        holder_moved_on: "correction_moved",
      } as const;
      if (error instanceof ApiFailure && Object.hasOwn(renamed, error.problem.code)) {
        const code = renamed[error.problem.code as keyof typeof renamed];
        throw new ApiFailure({ ...error.problem, code }, error.at);
      }
      throw error;
    });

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

  /** The setting as it is now, and whether it is still the one that the asker saw. */
  async function settingRequest(id: string, signal: AbortSignal): Promise<RequestDetails> {
    const asked = await staff.settingRequest(id, signal);
    const request = fromSetting(asked);
    const asOf = Date.parse(asked.as_of);
    if (asked.organisation_id !== null || asked.location_id !== null) {
      return { ...request, asOf, evidence: { kind: "notShown" } };
    }
    const [setting, currency] = await Promise.all([
      orNull(staff.setting(asked.name, {}, signal), signal),
      orNull(staff.setting("pricing.currency", {}, signal), signal),
    ]);
    if (!setting) return { ...request, asOf, evidence: { kind: "unread" } };
    const facts: SettingFacts = {
      name: setting.name,
      description: setting.description,
      kind: setting.kind,
      currency: typeof currency?.value === "string" ? currency.value : null,
      before: setting.value,
      after: asked.value,
      from: instant(asked.effective_from),
    };
    return {
      ...request,
      asOf,
      stillApplies: asked.status !== "open" || setting.version === asked.setting_version,
      evidence: { kind: "setting", setting: facts },
    };
  }

  async function evidenceFor(request: Request, signal: AbortSignal): Promise<Evidence> {
    if (request.about === "open_place") return placeFacts(request.subjectId, signal);
    if (request.about === "unknownStep") return { kind: "notShown" };
    if (request.about === "accept_hand_over") return problemOfRequest(request, signal);
    if (request.about === "correct_holder") return correctionOf(request, signal);
    if (request.about === "extra_code") return parcelOfCode(request, signal);
    const story = await orNull(parcelStory(api, reader, request.subjectId, signal), signal);
    return story ? { kind: "parcel", story } : { kind: "unread" };
  }

  const shownEvidence = (request: Request, signal: AbortSignal) =>
    evidenceFor(request, signal).catch((error: unknown): Evidence => {
      const wait = manyParcels(error);
      if (wait) return { kind: "manyParcels", ...wait };
      throw error;
    });

  const calls = {
    parcels: {
      list: (query: RequestQuery, signal: AbortSignal) =>
        staff.approvals(query, signal).then((page) => paged(page, page.items.map(fromApproval))),
      approve: staff.approve,
      decline: staff.decline,
    },
    places: {
      list: (query: RequestQuery, signal: AbortSignal) =>
        staff.openings(query, signal).then((page) => paged(page, page.items.map(fromOpening))),
      approve: staff.approveOpening,
      decline: staff.declineOpening,
    },
    people: {
      list: (query: RequestQuery, signal: AbortSignal) =>
        staff.staffRequests(query, signal).then((page) => paged(page, page.items.map(fromStaff))),
      approve: staff.approveStaff,
      decline: staff.declineStaff,
    },
    settings: {
      list: (query: RequestQuery, signal: AbortSignal) =>
        staff
          .settingRequests(query, signal)
          .then((page) => paged(page, page.items.map(fromSetting))),
      approve: staff.approveSetting,
      decline: staff.declineSetting,
    },
  } as const;

  return {
    list: async ({ group, status }, cursor, signal) => {
      const page = await calls[group].list({ status, limit: PAGE_SIZE, cursor }, signal);
      return { ...page, requests: await Promise.all(page.requests.map(named)) };
    },
    load: async (group, id, signal) => {
      if (group === "settings") return named(await settingRequest(id, signal));
      if (group === "people") {
        const asked = await staff.staffRequest(id, signal);
        const evidence = roleEvidence(asked);
        return { ...fromStaff(asked), asOf: Date.parse(asked.as_of), evidence };
      }
      const [request, asOf] =
        group === "places"
          ? await staff.opening(id, signal).then((one) => [fromOpening(one), one.as_of] as const)
          : await staff.approval(id, signal).then((one) => [fromApproval(one), one.as_of] as const);
      return named({
        ...request,
        asOf: Date.parse(asOf),
        evidence: await shownEvidence(request, signal),
      });
    },
    contact: (parcelId, signal) => staff.contact(parcelId, signal),
    approve: async (group, { id, version, correction }, key) => {
      const agreed = await calls[group].approve(id, { version }, key);
      return correction ? correct(id, correction, `${key}-correct`) : agreed;
    },
    decline: (group, { id, version }, key) => calls[group].decline(id, { version }, key),
    correct,
  };
}
