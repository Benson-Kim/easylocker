export const COUNTED = [
  "calls",
  "notices",
  "people",
  "settings",
  "approvals",
  "openings",
  "passedUp",
  "problems",
  "sellers",
  "devicesWaiting",
  "devicesFlagged",
  "devicesSilent",
  "placesFault",
  "placesOffline",
  "placesSuspended",
  "placesClosing",
] as const;
export type Counted = (typeof COUNTED)[number];

export interface Count {
  of: Counted;
  /** Null when it could not be counted. That is never the same as none. */
  count: number | null;
  /** There are more than we counted. */
  hasMore: boolean;
  /** Known only when every one of them is in the count. */
  oldestAt: number | null;
}

/** Whether a team has enough people to decide about what two of them did. */
export interface Team {
  team: "support" | "operations";
  people: number;
  needed: number;
}

export interface Overview {
  asOf: number;
  version: number;
  counts: readonly Count[];
  /** Those with too few. Null when it could not be read, and undefined for whoever may not. */
  tooFew?: readonly Team[] | null;
}

export interface DashboardPort {
  load: (signal: AbortSignal) => Promise<Overview>;
}
