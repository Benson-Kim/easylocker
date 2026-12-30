import type { LocationKind, LocationStatus } from "@easylocker/contracts";

import type { Money } from "../../lib/format/values";

export type PlaceKind = LocationKind;
export type PlaceStatus = LocationStatus;
export const PLACE_KINDS = [
  "point",
  "desk",
  "hub",
  "locker",
] as const satisfies readonly PlaceKind[];
export const PLACE_STATUSES = [
  "active",
  "planned",
  "offline",
  "fault",
  "suspended",
  "draining",
  "inactive",
] as const satisfies readonly PlaceStatus[];

export interface Place {
  id: string;
  version: number;
  name: string;
  shortName: string;
  kind: PlaceKind;
  status: PlaceStatus;
  address: string;
  landmark: string | null;
  area: string;
  lastHeardAt: number | null;
}

/** Local times as HH:MM. A place that closes at 00:00 is open until the end of the day. */
export interface Hours {
  opens: string;
  closes: string;
}

export interface Schedule {
  /** 0 is Monday. A day that is not in it is closed. */
  weekly: readonly (Hours & { weekday: number })[];
  /** Replaces the usual hours of one date. Without hours the place is closed. */
  days: readonly { date: string; hours: Hours | null }[];
}

export interface Terms {
  commission: Money;
  mostParcels: number;
  mostDays: number;
  /** YYYY-MM-DD. */
  from: string;
}

export interface PlaceCan {
  takesPayment: boolean;
  checksId: boolean;
  prints: boolean;
  letsBuyerLook: boolean;
}

export interface PlaceSize {
  lengthMm: number;
  widthMm: number;
  heightMm: number;
  weightG: number;
}

export interface PlaceDetails extends Place {
  asOf: number;
  can: PlaceCan;
  biggest: PlaceSize;
  position: { latitude: number; longitude: number };
  /** Null when it could not be read. */
  space: { reserved: number; here: number; evidence: number; most: number | null } | null;
  schedule: Schedule | null;
  terms: { state: "agreed"; version: number; terms: Terms } | { state: "none" } | null;
  /** A colleague's request to open it, for whoever may answer those. */
  waitingRequestId: string | null;
  /** What still holds a closing place open. */
  held: { items: readonly Held[]; hasMore: boolean } | null;
}

export interface Held {
  parcelId: string;
  kind: "reserved" | "occupied" | "evidence";
  since: number;
}

export interface PlaceFilter {
  status: PlaceStatus | null;
  kind: PlaceKind | null;
}

export interface PlacePage {
  asOf: number;
  places: readonly Place[];
  nextCursor: string | null;
}

export interface NewPlace {
  kind: Exclude<PlaceKind, "locker">;
  shortName: string;
  name: string;
  address: string;
  landmark: string;
  area: string;
  position: { latitude: number; longitude: number };
  biggest: PlaceSize;
  can: PlaceCan;
}

interface Step {
  placeId: string;
  version: number;
}

/** Every call rejects with ApiFailure. */
export interface PlacesPort {
  list: (filter: PlaceFilter, cursor: string | null, signal: AbortSignal) => Promise<PlacePage>;
  load: (placeId: string, signal: AbortSignal) => Promise<PlaceDetails>;
  areas: (signal: AbortSignal) => Promise<readonly { name: string; town: string }[]>;
  add: (place: NewPlace, key: string) => Promise<{ placeId: string }>;
  setHours: (request: Step & { schedule: Schedule }, key: string) => Promise<unknown>;
  setTerms: (request: Step & { terms: Terms }, key: string) => Promise<unknown>;
  open: (step: Step, key: string) => Promise<unknown>;
  askToOpen: (request: Step & { reason: string }, key: string) => Promise<{ requestId: string }>;
  close: (step: Step, key: string) => Promise<unknown>;
  reportFault: (step: Step, key: string) => Promise<unknown>;
  clearFault: (step: Step, key: string) => Promise<unknown>;
}
export type PlaceStep = Step;
