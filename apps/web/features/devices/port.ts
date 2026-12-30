export const DEVICE_KINDS = ["field_phone", "desk", "locker_controller", "operations"] as const;
export type DeviceKind = (typeof DEVICE_KINDS)[number];

export type DeviceStatus = "registered" | "active" | "suspended" | "revoked";
/** Why somebody puts a device on hold. `LEFT` is what the server writes by itself. */
export const HOLD_REASONS = [
  "LOST",
  "STOLEN",
  "THEFT",
  "WRONG_RECORDS",
  "COMPLAINT",
  "SAFETY",
  "OTHER",
] as const;
export type HoldReason = (typeof HOLD_REASONS)[number];
export type BlockReason = "REPORTED_LOST" | "COMPROMISED" | "RETIRED";

export interface Device {
  id: string;
  version: number;
  kind: DeviceKind;
  status: DeviceStatus;
  /** A device speaks for one person or for one place, for good. */
  userId: string | null;
  placeId: string | null;
  appVersion: string | null;
  model: string | null;
  /** Where the device says that its key is kept. */
  keyKept: string;
  lastHeardAt: number | null;
  batteryPercent: number | null;
  /** The highest number held, also behind missing ones. Nought when nothing came yet. */
  lastNumber: number;
  /** Every number up to it is here. */
  completeThrough: number;
  replacesId: string | null;
  flag: string | null;
  pairedAt: number;
  blocked: { at: number; reason: string; trusted: number } | null;
  /** While it is on hold. `by` is null when the server did it. */
  held: { at: number; reason: HoldReason | "LEFT"; note: string; by: string | null } | null;
}

export interface DeviceProblem {
  id: string;
  title: { kind: string; missing: { first: number; last: number } | null };
  raisedAt: number;
}

export interface DeviceDetails extends Device {
  asOf: number;
  placeName: string | null;
  /** The device it wants to replace. "unread" when it names one that could not be read. */
  old: Device | "unread" | null;
  /** Null when they could not be read, or this person may not see them. */
  problems: { items: readonly DeviceProblem[]; hasMore: boolean } | null;
}

export const DEVICE_VIEWS = [
  "registered",
  "flagged",
  "silent",
  "active",
  "suspended",
  "revoked",
] as const;
export type DeviceShow = (typeof DEVICE_VIEWS)[number];

export interface DeviceFilter {
  show: DeviceShow | null;
  kind: DeviceKind | null;
}

export interface DevicePage {
  asOf: number;
  devices: readonly Device[];
  nextCursor: string | null;
}

export interface DeviceStep {
  deviceId: string;
  version: number;
}
export interface Hold extends DeviceStep {
  reason: HoldReason;
  /** What happened, for a colleague who hears the person. */
  note: string;
}
export interface Block extends DeviceStep {
  reason: BlockReason;
  /** Later numbers wait for a person. Null for the last one held. */
  trusted: number | null;
}

/** Every call rejects with ApiFailure. */
export interface DevicesPort {
  list: (filter: DeviceFilter, cursor: string | null, signal: AbortSignal) => Promise<DevicePage>;
  load: (deviceId: string, signal: AbortSignal) => Promise<DeviceDetails>;
  approve: (step: DeviceStep, key: string) => Promise<unknown>;
  hold: (request: Hold, key: string) => Promise<unknown>;
  release: (step: DeviceStep, key: string) => Promise<unknown>;
  block: (request: Block, key: string) => Promise<unknown>;
}
