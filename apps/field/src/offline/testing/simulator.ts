import { readFileSync } from "node:fs";

import type { Algorithm } from "../ports";
import type { EventBatch } from "../wire/batch";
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
  "phone-cloned",
] as const;

export interface DeviceSeeds {
  readonly device_id: string;
  readonly signing_seed: string;
  readonly mac_seed: string;
  readonly platform_seed: string;
}

interface KeyLine {
  readonly alg: Algorithm;
  readonly key_id: string;
  readonly public_key: string;
}

interface DeviceLine {
  readonly type: "device";
  readonly device_id: string;
  readonly key: KeyLine;
  readonly platform_key: KeyLine;
}

type Line =
  | DeviceLine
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

export function deviceOf(name: (typeof SCENARIOS)[number], deviceId: string): DeviceLine {
  for (const line of readScenario(name)) {
    if (line.type === "device" && line.device_id === deviceId) return line;
  }
  throw new Error("no such device in the scenario");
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

export function seedsOf(deviceId: string): DeviceSeeds {
  const found = seeds.devices.find(({ device_id }) => device_id === deviceId);
  if (found === undefined) throw new Error("no such device in the fixtures");
  return found;
}
