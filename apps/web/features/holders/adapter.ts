import type { ApiClient } from "../../lib/api/client";
import { type StaffApi, staffApi } from "../../lib/api/staffApi";
import { parcelStory, type StoryReader } from "../staff-parcel/adapter";
import type { ParcelStory } from "../staff-parcel/port";
import type { Choice, HolderFacts, HoldersPort, WaitingCorrection } from "./port";
import { ridersOf } from "./riders";

const MOST = 100;
const MOST_PLACES = 1_000;
const MOST_PROBLEMS = 10;
const MOST_WAITING = 20;

export interface HoldersReader extends StoryReader {
  organisationId: string;
  seesPlaces: boolean;
}

const placeChoice = (one: { id: string; name: string | null; area: string | null }): Choice => ({
  id: one.id,
  name: one.name,
  detail: one.area,
  phoneEnd: null,
});

const byName = (a: Choice, b: Choice) => (a.name ?? "").localeCompare(b.name ?? "");

async function everyPlace(staff: StaffApi, signal: AbortSignal): Promise<Choice[]> {
  const found: Choice[] = [];
  let cursor: string | null = null;
  do {
    const page: Awaited<ReturnType<StaffApi["places"]>> = await staff.places(
      { limit: MOST, cursor },
      signal,
    );
    found.push(...page.items.map(placeChoice));
    cursor = page.next_cursor;
  } while (cursor !== null && found.length < MOST_PLACES);
  return found.sort(byName);
}

type NamedDto = Awaited<ReturnType<StaffApi["problem"]>>["holders"][number];

/** Everyone that the records about this parcel name. The server sends no ids with the parcel. */
async function namedIn(
  staff: StaffApi,
  { problems }: ParcelStory,
  signal: AbortSignal,
): Promise<NamedDto[]> {
  const read = await Promise.all(
    (problems ?? []).slice(0, MOST_PROBLEMS).map(({ id }) =>
      staff.problem(id, signal).catch(() => {
        signal.throwIfAborted();
        return null;
      }),
    ),
  );
  return read.flatMap((problem) => problem?.holders ?? []);
}

function placesAmong({ destinationPlace }: ParcelStory, named: readonly NamedDto[]): Choice[] {
  const places = named
    .filter(({ kind, name }) => kind === "LOCATION" && name !== null)
    .map(placeChoice);
  const all = destinationPlace ? [placeChoice(destinationPlace), ...places] : places;
  return [...new Map(all.map((one) => [one.id, one])).values()].sort(byName);
}

export function holdersAdapter(api: ApiClient, reader: HoldersReader): HoldersPort {
  const staff = staffApi(api);
  const orNull = <Value>(asked: Promise<Value>, signal: AbortSignal) =>
    asked.catch(() => {
      signal.throwIfAborted();
      return null;
    });

  /** The server finds a correction only by its own id, so each one that waits is looked at. */
  async function waitingFor(parcelId: string, signal: AbortSignal): Promise<WaitingCorrection[]> {
    const pages = await Promise.all(
      ["open", "approved"].map((status) =>
        staff.approvals({ kind: "correct_holder", status, limit: MOST_WAITING }, signal),
      ),
    );
    const asked = pages.flatMap(({ items }) => items);
    const read = await Promise.all(
      asked.map(async ({ id, subject_id: subject, status }) => {
        const { parcel_id: about, applied_at: made } = await staff.correction(subject, signal);
        return about === parcelId && made === null
          ? [{ approvalId: id, isAgreed: status === "approved" }]
          : [];
      }),
    );
    return read.flat();
  }

  async function facts(
    parcelId: string,
    signal: AbortSignal,
    { isCorrection }: { isCorrection: boolean },
  ): Promise<HolderFacts> {
    const story = await parcelStory(api, reader, parcelId, signal);
    const [named, places, riders, waiting] = await Promise.all([
      isCorrection ? namedIn(staff, story, signal) : [],
      isCorrection && reader.seesPlaces ? orNull(everyPlace(staff, signal), signal) : null,
      orNull(ridersOf(api, reader.organisationId, signal), signal),
      isCorrection ? orNull(waitingFor(parcelId, signal), signal) : [],
    ]);
    return {
      asOf: story.asOf,
      version: story.version,
      story,
      places: places ?? placesAmong(story, named),
      hasEveryPlace: places !== null,
      sellerId: named.find(({ kind }) => kind === "SELLER")?.id ?? null,
      riders,
      waiting,
    };
  }

  return {
    forCorrection: (parcelId, signal) => facts(parcelId, signal, { isCorrection: true }),
    forRider: (parcelId, signal) => facts(parcelId, signal, { isCorrection: false }),
    contact: (parcelId, signal) => staff.contact(parcelId, signal),
    write: async (written, key) => {
      const { parcelId, to, happenedAt, evidence, hasAskedBuyer, correctsLastHandoff } = written;
      const { id } = await staff.writeCorrection(
        {
          parcel_id: parcelId,
          to_holder: { kind: to.kind as "RIDER", id: to.id },
          happened_at: new Date(happenedAt).toISOString(),
          evidence,
          recipient_agrees: hasAskedBuyer,
          corrects_last_handoff: correctsLastHandoff,
        },
        `${key}-write`,
      );
      const asked = await staff.askApproval(
        { kind: "correct_holder", subject_id: id, reason: evidence },
        `${key}-ask`,
      );
      return { approvalId: asked.id };
    },
    giveToRider: ({ parcelId, version, riderId }, key) =>
      staff.giveToRider(parcelId, { version, rider_id: riderId }, key),
  };
}
