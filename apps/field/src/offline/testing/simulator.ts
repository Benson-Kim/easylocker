import { readFileSync } from "node:fs";

import type { EventBatch } from "../wire/batch";
import type { DeviceEvent } from "../wire/deviceEvent";
import type { GrantBatch } from "../wire/grantBatch";

const FOLDER = new URL("../../../fixtures/", import.meta.url);

export const SCENARIOS = [
  "example-a-shop-offline",
  "example-d-one-code-twice",
  "phone-offline-all-day",
  "paper-after-heartbeat",
  "clock-set-back",
  "revoked-code-offline",
  "malformed-event",
  "log-tampered",
  "sequence-gap",
] as const;

export interface DeviceSeeds {
  readonly device_id: string;
  readonly signing_seed: string;
  readonly mac_seed: string;
  readonly platform_seed: string;
}

export interface EncodingVector {
  readonly name: string;
  readonly wire: DeviceEvent;
  readonly signed_bytes_hex: string;
  readonly hash: string;
}

type Line =
  | { readonly type: "device"; readonly device_id: string; readonly public_key: string }
  | { readonly type: "batch"; readonly batch: EventBatch; readonly expected_ack: unknown }
  | { readonly type: "grant_batch"; readonly at_ms: number; readonly batch: GrantBatch }
  | { readonly type: "other" };

export function readScenario(name: (typeof SCENARIOS)[number]): readonly Line[] {
  const text = readFileSync(new URL(`${name}.jsonl`, FOLDER), "utf8");
  return text
    .trimEnd()
    .split("\n")
    .map((line) => JSON.parse(line) as Line);
}

function readJson<Value>(name: string): Value {
  return JSON.parse(readFileSync(new URL(name, FOLDER), "utf8")) as Value;
}

export const seeds = readJson<{
  readonly devices: readonly DeviceSeeds[];
  readonly entries: readonly {
    readonly grant_id: string;
    readonly entry: readonly [string, string];
  }[];
}>("seeds.json");

export const encoding = readJson<{
  readonly signing_seed: string;
  readonly public_key: string;
  readonly events: readonly EncodingVector[];
}>("encoding.json");

export function seedsOf(deviceId: string): DeviceSeeds {
  const found = seeds.devices.find(({ device_id }) => device_id === deviceId);
  if (found === undefined) throw new Error("no such device in the fixtures");
  return found;
}
