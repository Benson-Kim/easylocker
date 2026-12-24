import { readdirSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, test } from "vitest";

import * as rules from "./index";

interface VectorCase {
  name: string;
  input: unknown;
  expected: unknown;
}

interface VectorFile {
  rule: string;
  cases: VectorCase[];
}

type Input<T> = T & Record<string, unknown>;

const INVALID = { error: "INVALID_INPUT" };
const vectorDir = fileURLToPath(new URL("../vectors/", import.meta.url));

function camelise(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(camelise);
  if (value === null || typeof value !== "object") return value;
  return Object.fromEntries(
    Object.entries(value).map(([key, inner]) => [
      key.replace(/_([a-z])/g, (_, letter: string) => letter.toUpperCase()),
      camelise(inner),
    ]),
  );
}

function fromHex(hex: string): rules.Bytes {
  return Uint8Array.from(hex.match(/../g) ?? [], (pair) => Number.parseInt(pair, 16));
}

type RawContext = Omit<rules.CustodyContext, "device"> & {
  device: Omit<rules.Device, "compartmentIds"> & { compartmentIds: string[] };
};

function toContext(raw: RawContext): rules.CustodyContext {
  const compartmentIds = new Set(raw.device.compartmentIds);
  return { ...raw, device: { ...raw.device, compartmentIds } };
}

function runner<T>(run: (input: Input<T>) => unknown): (input: unknown) => Promise<unknown> {
  return async (input) => run(camelise(input) as Input<T>);
}

const RUNNERS: Record<string, (input: unknown) => Promise<unknown>> = {
  fit_problems: runner<{ parcel: rules.ParcelSize; limit: rules.ParcelSize }>((input) => {
    const problems = rules.fitProblems(input.parcel, input.limit);
    expect(rules.parcelFits(input.parcel, input.limit)).toBe(problems.length === 0);
    return problems;
  }),
  generate_tracking_number: runner<{ draws: number[] }>(({ draws }) => {
    const remaining = [...draws];
    return rules.generateTrackingNumber(() => remaining.shift() ?? Number.NaN);
  }),
  parse_tracking_number: runner<{ text: string }>(({ text }) => rules.parseTrackingNumber(text)),
  make_verifier: runner<rules.CodeEntry & { deviceKeyHex: string; grantId: string }>((input) =>
    rules.makeVerifier(fromHex(input.deviceKeyHex), input.grantId, input),
  ),
  verify_handover_code: runner<
    rules.CodeEntry & {
      deviceKeyHex: string;
      grant: rules.ArmedGrant;
      failedAttempts: number;
      usedGrantIds: string[];
      nowMs: number;
    }
  >(async (input) => {
    const { outcome, state } = await rules.verifyHandoverCode(
      fromHex(input.deviceKeyHex),
      input.grant,
      input,
      { failedAttempts: input.failedAttempts, usedGrantIds: new Set(input.usedGrantIds) },
      input.nowMs,
    );
    return {
      outcome,
      failed_attempts: state.failedAttempts,
      used_grant_ids: [...state.usedGrantIds].sort(),
    };
  }),
  normalise_phone: runner<{ text: string; defaultCountry: string }>((input) =>
    rules.normalisePhone(input.text, input.defaultCountry),
  ),
  phone_suffix: runner<{ e164: string }>(({ e164 }) => rules.phoneSuffix(e164)),
  normalise_identifier: runner<{
    country: string;
    partyType: rules.PartyType;
    kind: rules.IdentifierKind;
    value: string;
  }>((input) => rules.normaliseIdentifier(input.country, input.partyType, input.kind, input.value)),
  identifier_kinds: runner<{ country: string; partyType: rules.PartyType }>((input) =>
    rules.identifierKinds(input.country, input.partyType),
  ),
  judge_event: runner<{
    event: rules.CustodyEvent | null;
    receipt: rules.Receipt;
    context: RawContext;
  }>((input) => rules.judgeEvent(input.event, input.receipt, toContext(input.context))),
  rejudge_pending_event: runner<{
    event: rules.CustodyEvent;
    context: RawContext;
    receivedAtMs: number;
    nowMs: number;
  }>((input) =>
    rules.rejudgePendingEvent(
      input.event,
      toContext(input.context),
      input.receivedAtMs,
      input.nowMs,
    ),
  ),
};

const files = readdirSync(vectorDir, { recursive: true, encoding: "utf8" })
  .filter((name) => name.endsWith(".json"))
  .sort()
  .map((name) => ({
    name,
    content: JSON.parse(readFileSync(`${vectorDir}${name}`, "utf8")) as VectorFile,
  }));

describe.each(files)("$name", ({ content }) => {
  test.each(content.cases)("$name", async ({ input, expected }) => {
    const run = RUNNERS[content.rule];
    if (run === undefined) throw new Error(`no runner for ${content.rule}`);
    if (JSON.stringify(expected) === JSON.stringify(INVALID)) {
      await expect(run(input)).rejects.toBeInstanceOf(rules.InvalidRuleInputError);
    } else {
      expect(await run(input)).toEqual(expected);
    }
  });
});

test("every rule has vectors and no file is empty", () => {
  expect(new Set(files.map(({ content }) => content.rule))).toEqual(new Set(Object.keys(RUNNERS)));
  expect(files.every(({ content }) => content.cases.length > 0)).toBe(true);
});
