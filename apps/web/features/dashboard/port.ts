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

export interface Overview {
  asOf: number;
  version: number;
  counts: readonly Count[];
}

export interface DashboardPort {
  load: (signal: AbortSignal) => Promise<Overview>;
}
