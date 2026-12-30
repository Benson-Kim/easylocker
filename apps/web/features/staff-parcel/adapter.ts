import type { ApiClient } from "../../lib/api/client";
import { ApiFailure } from "../../lib/api/failure";
import { type StaffApi, staffApi } from "../../lib/api/staffApi";
import { parcelDetails } from "../parcel-detail/adapter";
import { ourWordOf, problemOf } from "../problems/adapter";
import type { CodeRecord, ParcelStory, StaffParcelPort } from "./port";

const CODES_SHOWN = 50;
const PROBLEMS_SHOWN = 50;

type GrantDto = Awaited<ReturnType<StaffApi["codes"]>>["items"][number];

export function codeRecords(items: readonly GrantDto[]): CodeRecord[] {
  const newest = new Map<string, number>();
  const handOff = ({ purpose, leg_id }: GrantDto) => `${purpose} ${leg_id ?? ""}`;
  for (const item of items) {
    const key = handOff(item);
    newest.set(key, Math.max(newest.get(key) ?? 0, item.generation));
  }
  return items.map((item) => ({
    id: item.id,
    version: item.version,
    purpose: item.purpose,
    status: item.status,
    heldBy: item.held_by,
    turn: item.generation,
    wrongTries: item.wrong_tries,
    wrongTriesAllowed: item.wrong_tries_allowed,
    madeAt: Date.parse(item.created_at),
    worksUntil: Date.parse(item.expires_at),
    isReplaced: item.generation < (newest.get(handOff(item)) ?? 0),
  }));
}

export interface StoryReader {
  seesCodes: boolean;
  seesProblems: boolean;
}

/** Everything about one parcel that the server tells. What could not be read is null, never empty. */
export async function parcelStory(
  api: ApiClient,
  reader: StoryReader,
  parcelId: string,
  signal: AbortSignal,
): Promise<ParcelStory> {
  const staff = staffApi(api);
  const missing = () => {
    signal.throwIfAborted();
    return null;
  };
  const [parcel, codes, problems] = await Promise.all([
    api.parcel(parcelId, signal),
    reader.seesCodes ? staff.codes(parcelId, { limit: CODES_SHOWN }, signal).catch(missing) : null,
    reader.seesProblems
      ? staff.problems({ parcel_id: parcelId, limit: PROBLEMS_SHOWN }, signal).catch(missing)
      : null,
  ]);
  const isWithRecipient = parcel.handoffs.at(-1)?.to_party.kind === "RECIPIENT";
  const word =
    reader.seesProblems && isWithRecipient
      ? await staff.ourWord(parcelId, signal).catch(missing)
      : null;
  return {
    asOf: Date.parse(parcel.as_of),
    version: parcel.version,
    parcel: parcelDetails(parcel),
    destinationPlace: parcel.destination.location && {
      id: parcel.destination.location.id,
      name: parcel.destination.name,
      area: parcel.destination.location.area,
    },
    codes: codes && { items: codeRecords(codes.items), hasMore: codes.next_cursor !== null },
    problems: problems && problems.items.map(problemOf),
    ourWord: word && ourWordOf(word),
  };
}

/** The same words mean two things on the server: asking for a second person, and being the first. */
function needingTwo(error: unknown): never {
  if (error instanceof ApiFailure && error.problem.code === "second_person_needed") {
    throw new ApiFailure({ ...error.problem, code: "two_people_needed" }, error.at);
  }
  throw error;
}

export function staffParcelAdapter(api: ApiClient, reader: StoryReader): StaffParcelPort {
  const staff = staffApi(api);
  return {
    load: (parcelId, signal) => parcelStory(api, reader, parcelId, signal),
    contact: (parcelId, signal) => staff.contact(parcelId, signal),
    sendAgain: ({ codeId, reason }, key) => staff.resendCode(codeId, { reason }, key),
    replace: ({ codeId, version, reason, isPersonChecked, approvalId }, key) =>
      staff
        .replaceCode(
          codeId,
          { version, reason, person_checked: isPersonChecked, approval_id: approvalId },
          key,
        )
        .catch(needingTwo),
    sendBack: ({ parcelId, version, reason }, key) =>
      staff.sendBack(parcelId, { version, staff_reason: reason }, key),
    neverGotIt: ({ parcelId, note }, key) => staff.neverGotIt(parcelId, { note }, key),
    askSecond: async ({ kind, subjectId, reason }, key) => ({
      approvalId: (await staff.askApproval({ kind, subject_id: subjectId, reason }, key)).id,
    }),
  };
}
