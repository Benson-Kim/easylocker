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
}

export interface SettingDetails extends Setting {
  asOf: number;
  /** Counts the changes made for the same place, or for everywhere. */
  version: number;
  currency: string | null;
  placeName: string | null;
  /** Newest first. Null when they could not be read. */
  history: { items: readonly PastValue[]; hasMore: boolean } | null;
}

export interface SettingChange {
  name: string;
  placeId: string | null;
  version: number;
  value: SettingValue;
  /** Null for at once. */
  from: number | null;
}

/** Every call rejects with ApiFailure. */
export interface SettingsPort {
  list: (placeId: string | null, signal: AbortSignal) => Promise<SettingsList>;
  load: (name: string, placeId: string | null, signal: AbortSignal) => Promise<SettingDetails>;
  change: (change: SettingChange, key: string) => Promise<unknown>;
}
