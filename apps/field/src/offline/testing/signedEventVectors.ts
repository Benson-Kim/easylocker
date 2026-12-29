import { readdirSync, readFileSync } from "node:fs";

import type { Algorithm } from "../ports";
import type { DeviceEvent, EventBody } from "../wire/deviceEvent";

const FOLDER = new URL("../../../../../packages/rules/vectors/signed_event/", import.meta.url);

interface VectorCase<Input, Expected> {
  readonly name: string;
  readonly layer?: "parse";
  readonly input: Input;
  readonly expected: Expected;
}

export type CanonicalCase = VectorCase<
  { readonly json: string },
  { readonly canonical: string; readonly sha256: string } | { readonly error: string }
>;

export type SignCase = VectorCase<
  { readonly alg: Algorithm; readonly private_key_hex: string; readonly event: EventBody },
  {
    readonly public_key: string;
    readonly key_id: string;
    readonly signed_bytes_hex: string;
    readonly hash: string;
    readonly event: DeviceEvent;
  }
>;

export type ReadCase = VectorCase<
  { readonly alg: Algorithm; readonly public_key: string; readonly event_json: string },
  { readonly accepted: boolean; readonly reason: string | null; readonly hash: string | null }
>;

interface Cases {
  readonly canonical_json: CanonicalCase;
  readonly sign_event: SignCase;
  readonly read_event: ReadCase;
}

interface VectorFile {
  readonly rule: string;
  readonly runtimes: readonly string[];
  readonly cases: readonly unknown[];
}

const files = readdirSync(FOLDER)
  .filter((name) => name.endsWith(".json"))
  .map((name) => JSON.parse(readFileSync(new URL(name, FOLDER), "utf8")) as VectorFile)
  .filter(({ runtimes }) => runtimes.includes("field_app"));

export const rulesWithVectors: ReadonlySet<string> = new Set(files.map(({ rule }) => rule));

/** `JSON.parse` hides what the cases marked "parse" are about, so they cannot run here. */
export function casesOf<Rule extends keyof Cases>(rule: Rule): readonly Cases[Rule][] {
  return files
    .filter((file) => file.rule === rule)
    .flatMap(({ cases }) => cases as readonly Cases[Rule][])
    .filter(({ layer }) => layer !== "parse");
}
