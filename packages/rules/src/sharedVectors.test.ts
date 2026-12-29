import { createHash } from "node:crypto";
import { readdirSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import Ajv from "ajv";
import { describe, expect, test } from "vitest";

import * as rules from "./index";

interface VectorCase {
  name: string;
  input: unknown;
  expected: unknown;
}

interface VectorFile {
  rule: string;
  runtimes: string[];
  cases: VectorCase[];
}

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

function fromHex(hex: string): Uint8Array {
  return Uint8Array.from(hex.match(/../g) ?? [], (pair) => Number.parseInt(pair, 16));
}

function snakeise(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(snakeise);
  if (value === null || typeof value !== "object") return value;
  return Object.fromEntries(
    Object.entries(value).map(([key, inner]) => [
      key.replace(/[A-Z]/g, (letter) => `_${letter.toLowerCase()}`),
      snakeise(inner),
    ]),
  );
}

type RawDevice = Omit<rules.Device, "compartmentIds"> & { compartmentIds: string[] };
type RawContext = Omit<rules.CustodyContext, "device"> & { device: RawDevice };
type CodeInput = rules.CodeEntry & { deviceKeyHex: string };
type CheckInput = CodeInput & { state: rules.VerifierState; nowMs: number };

function toDevice(raw: RawDevice): rules.Device {
  return { ...raw, compartmentIds: new Set(raw.compartmentIds) };
}

function toContext(raw: RawContext): rules.CustodyContext {
  return { ...raw, device: toDevice(raw.device) };
}

function runner<T>(run: (input: T) => unknown): (input: unknown) => Promise<unknown> {
  return async (input) => snakeise(await run(camelise(input) as T));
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
  find_tracking_number: runner<{ text: string }>(({ text }) => rules.findTrackingNumber(text)),
  parse_tracking_number: runner<{ text: string }>(({ text }) => rules.parseTrackingNumber(text)),
  make_verifier: runner<CodeInput & { terms: rules.GrantTerms }>((input) =>
    rules.makeVerifier(fromHex(input.deviceKeyHex), input.terms, input),
  ),
  verify_handover_code: runner<CheckInput & { grant: rules.ArmedGrant }>((input) =>
    rules.verifyHandoverCode(
      fromHex(input.deviceKeyHex),
      input.grant,
      input,
      input.state,
      input.nowMs,
    ),
  ),
  verify_keypad_entry: runner<
    CheckInput & { grants: rules.ArmedGrant[]; limit: rules.KeypadLimit }
  >((input) =>
    rules.verifyKeypadEntry(
      fromHex(input.deviceKeyHex),
      input.grants,
      input,
      input.state,
      input.nowMs,
      input.limit,
    ),
  ),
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
  judge_envelope: runner<{ receipt: rules.Receipt; device: RawDevice }>((input) =>
    rules.judgeEnvelope(input.receipt, toDevice(input.device)),
  ),
  effective_time_ms: runner<{
    occurredAtMs: number;
    receipt: rules.Receipt;
    clockSkewMs: number;
  }>((input) => rules.effectiveTimeMs(input.occurredAtMs, input.receipt, input.clockSkewMs)),
  credential_for: runner<{ fromKind: rules.HolderKind; toKind: rules.HolderKind }>((input) =>
    rules.credentialFor(input.fromKind, input.toKind),
  ),
  judge_event: runner<{
    event: rules.CustodyEvent | null;
    receipt: rules.Receipt;
    context: RawContext;
  }>((input) => rules.judgeEvent(input.event, input.receipt, toContext(input.context))),
  rejudge_pending_event: runner<{
    event: rules.CustodyEvent;
    receipt: rules.Receipt;
    context: RawContext;
    nowMs: number;
  }>((input) =>
    rules.rejudgePendingEvent(input.event, input.receipt, toContext(input.context), input.nowMs),
  ),
  position_hash: runner<rules.SaltedPosition>((position) =>
    createHash("sha256").update(rules.positionText(position)).digest("hex"),
  ),
  judge_visit: runner<{
    reason: rules.VisitReason;
    facts: rules.VisitFacts | null;
    saidPaid: boolean;
    terms: rules.VisitTerms;
  }>((input) => rules.judgeVisit(input.reason, input.facts, input.saidPaid, input.terms)),
};

const files = readdirSync(vectorDir, { recursive: true, encoding: "utf8" })
  .filter((name) => name.endsWith(".json"))
  .sort()
  .map((name) => ({
    name,
    content: JSON.parse(readFileSync(`${vectorDir}${name}`, "utf8")) as VectorFile,
  }));

const ours = files.filter(({ content }) => content.runtimes.includes("typescript"));

describe.each(ours)("$name", ({ content }) => {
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
  expect(new Set(ours.map(({ content }) => content.rule))).toEqual(new Set(Object.keys(RUNNERS)));
  expect(files.every(({ content }) => content.cases.length > 0)).toBe(true);
});

test("every vector file matches the schema", () => {
  const schemaPath = fileURLToPath(new URL("../vector.schema.json", import.meta.url));
  const schema = JSON.parse(readFileSync(schemaPath, "utf8")) as object;
  const validate = new Ajv({ allErrors: true }).compile(schema);
  const problems = files.flatMap(({ name, content }) =>
    validate(content)
      ? []
      : (validate.errors ?? []).map(({ dataPath, message }) => `${name}${dataPath} ${message}`),
  );
  expect(problems).toEqual([]);
});
