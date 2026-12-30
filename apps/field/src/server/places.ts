import type { Answers, LocationItem, ScheduleView } from "@easylocker/contracts";

import { type Answer, answered } from "../work/answer";
import type { ApiClient, ApiResult } from "./apiClient";

/** A shop, a desk or a hub that a phone can speak for. */
export interface Place {
  readonly id: string;
  readonly name: string;
  readonly area: string;
  readonly address: string;
  readonly kind: "point" | "desk" | "hub";
}

export type PlaceStatus = LocationItem["status"];

export interface OpenDay {
  /** Minutes from midnight in Kenya. */
  readonly opens: number;
  readonly closes: number;
}

/** What the server says about the shop itself. */
export interface PlaceState {
  readonly status: PlaceStatus;
  readonly space: {
    readonly most: number | null;
    readonly used: number;
    readonly promised: number;
    readonly evidence: number;
  };
  /** Monday first. Null for a day on which the shop is closed. */
  readonly week: readonly (OpenDay | null)[];
  /** Days that differ from their week, as `2026-12-25`. */
  readonly special: readonly { readonly day: string; readonly open: OpenDay | null }[];
}

export function answerOf<Body, Value>(
  result: ApiResult<Body>,
  nowMs: number,
  read: (body: Body) => Value,
) {
  switch (result.state) {
    case "OK":
      return answered(read(result.body), result.atMs ?? nowMs);
    case "NO_ANSWER":
      return { state: "NO_NETWORK" } as const;
    case "PROBLEM": {
      const { status, code, reference } = result.problem;
      if (status === 401 || status === 403 || status === 404) {
        return { state: "REFUSED", code: code ?? "", reference } as const;
      }
      return { state: "FAILED", reference } as const;
    }
  }
}

type Named = Pick<LocationItem | Answers["GET /locations/{locationId}"], keyof Place>;

const placeOf = ({ id, name, area, address, kind }: Named): Place => ({
  id,
  name,
  area,
  address,
  kind: kind === "locker" ? "point" : kind,
});

const MOST = 100;

/** The places of the organisation that this person works for. A locker has a phone of its own. */
export async function placesOf(api: ApiClient, nowMs: number): Promise<Answer<readonly Place[]>> {
  const result = await api.send({ address: "GET /locations", query: { limit: MOST } });
  return answerOf(result, nowMs, ({ items }) =>
    items.filter(({ kind }) => kind !== "locker").map(placeOf),
  );
}

/** Whether the person who has just signed in may work here. The server decides it, not the phone. */
export async function worksAt(api: ApiClient, placeId: string, nowMs: number) {
  const parts = { locationId: placeId };
  const result = await api.send({ address: "GET /locations/{locationId}", parts });
  return answerOf(result, nowMs, placeOf);
}

const minutes = (clock: string) => {
  const [hours = 0, rest = 0] = clock.split(":").map(Number);
  return hours * 60 + rest;
};

export async function readPlace(
  api: ApiClient,
  placeId: string,
  nowMs: number,
): Promise<Answer<PlaceState>> {
  const parts = { locationId: placeId };
  const [occupancy, schedule] = await Promise.all([
    api.send({ address: "GET /locations/{locationId}/occupancy", parts }),
    api.send({ address: "GET /locations/{locationId}/opening-hours", parts }),
  ]);
  const hours = answerOf(schedule, nowMs, hoursOf);
  if (hours.state !== "OK") return hours;
  return answerOf(occupancy, nowMs, ({ status, max_parcels, occupied, reserved, evidence }) => {
    const space = { most: max_parcels, used: occupied, promised: reserved, evidence };
    return { status, space, ...hours.value };
  });
}

const END_OF_DAY = 24 * 60;
/** Midnight as a closing time is the end of the day, not its beginning. */
const closing = (clock: string) => minutes(clock) || END_OF_DAY;

const DAYS = [0, 1, 2, 3, 4, 5, 6];
type Hours = ScheduleView["schedule"]["weekly"][number]["hours"];

/** A shop that closes over lunch is shown from its first opening to its last closing. */
const spanOf = (hours: readonly Hours[]): OpenDay | null =>
  hours.length === 0
    ? null
    : {
        opens: Math.min(...hours.map(({ opens }) => minutes(opens))),
        closes: Math.max(...hours.map(({ closes }) => closing(closes))),
      };

function hoursOf({ schedule }: ScheduleView): Pick<PlaceState, "week" | "special"> {
  const { weekly, exceptions } = schedule;
  return {
    week: DAYS.map((day) =>
      spanOf(weekly.filter(({ weekday }) => weekday === day).map(({ hours }) => hours)),
    ),
    special: exceptions.map(({ on_date: day, hours }) => ({
      day,
      open: hours === null ? null : spanOf([hours]),
    })),
  };
}
