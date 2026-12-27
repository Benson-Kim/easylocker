export type SettingValue = boolean | number | string;
export type SettingKind = "whole_number" | "amount" | "switch" | "currency";
export type SettingSource = "default" | "platform" | "organisation" | "location";

export interface Setting {
  name: string;
  /** The server's own sentence about it, in English only. */
  description: string;
  kind: string;
  least: number | null;
  most: number | null;
  value: SettingValue;
  source: string;
  /** Whether one place may have a value of its own. */
  isPerPlace: boolean;
  /** Whether anything below the whole service may have a value of its own. */
  canDiffer: boolean;
  /** False when no part of the service reads it. */
  isUsed: boolean;
  /** Whether a change waits until a colleague agrees. */
  needsTwo: boolean;
}

export interface SettingsList {
  asOf: number;
  settings: readonly Setting[];
  /** What amounts are in. Null when nobody could say. */
  currency: string | null;
  placeName: string | null;
}

export interface PastValue {
  id: string;
  revision: number;
  value: SettingValue;
  from: number;
  by: string;
  savedAt: number;
  reason: string | null;
  /** Whoever agreed to it. Null when one person was enough. */
  approvedBy: string | null;
}

/** A change that somebody asked for and nobody has answered. */
export interface WaitingChange {
  id: string;
  value: SettingValue;
  /** Null for as soon as somebody agrees. */
  from: number | null;
  reason: string;
  by: string;
  askedAt: number;
  endsAt: number;
}

export interface SettingDetails extends Setting {
  asOf: number;
  /** Counts the changes made for the same place, or for everywhere. */
  version: number;
  currency: string | null;
  placeName: string | null;
  /** Newest first. Null when they could not be read. */
  history: { items: readonly PastValue[]; hasMore: boolean } | null;
  /** Whether the server keeps the reason for a change. */
  keepsReason: boolean;
  /** Null when none waits, or when this setting needs one person only. */
  waiting: WaitingChange | "unread" | null;
}

export interface SettingChange {
  name: string;
  placeId: string | null;
  version: number;
  value: SettingValue;
  /** Null for at once. */
  from: number | null;
  reason: string | null;
  /** Asks a colleague instead of changing it. */
  needsTwo: boolean;
}

/** Every call rejects with ApiFailure. */
export interface SettingsPort {
  list: (placeId: string | null, signal: AbortSignal) => Promise<SettingsList>;
  load: (name: string, placeId: string | null, signal: AbortSignal) => Promise<SettingDetails>;
  change: (change: SettingChange, key: string) => Promise<unknown>;
}
