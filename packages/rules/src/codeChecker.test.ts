import { beforeAll, expect, test } from "vitest";

import {
  type ArmedGrant,
  EMPTY_VERIFIER_STATE,
  HandoverCodeChecker,
  InvalidRuleInputError,
  makeVerifier,
  type VerifierState,
  type VerifierStateStore,
  verifyHandoverCode,
} from "./index";

const key = Uint8Array.from({ length: 32 }, (_, index) => index);
const terms = {
  grantId: "3f2b8c1e-5d47-4a90-8b6e-0c1d2e3f4a5b",
  notBeforeMs: 1_000,
  expiresAtMs: 9_000,
  attemptLimit: 5,
};
const right = { code: "482915", phoneSuffix: "5678" };
const wrong = { code: "000000", phoneSuffix: "5678" };
let grant: ArmedGrant;

beforeAll(async () => {
  grant = { terms, verifier: await makeVerifier(key, terms, right) };
});

function memoryStore(): VerifierStateStore {
  let stored: string | null = null;
  return {
    load: async () => (stored === null ? null : (JSON.parse(stored) as VerifierState)),
    save: async (state) => {
      stored = JSON.stringify(state);
    },
  };
}

function checker(store: VerifierStateStore): HandoverCodeChecker {
  const keypadLimit = { maxMisses: 3, lockoutMs: 60_000 };
  return new HandoverCodeChecker({ deviceKey: key, store, nowMs: () => 2_000, keypadLimit });
}

test.each([Number.NaN, Number.POSITIVE_INFINITY, 2_000.5, undefined])(
  "%s is refused as a number",
  async (bad) => {
    const value = bad as number;
    const attempts = [
      verifyHandoverCode(key, grant, right, EMPTY_VERIFIER_STATE, value),
      verifyHandoverCode(
        key,
        { ...grant, terms: { ...terms, expiresAtMs: value } },
        right,
        EMPTY_VERIFIER_STATE,
        2_000,
      ),
      verifyHandoverCode(
        key,
        grant,
        right,
        {
          ...EMPTY_VERIFIER_STATE,
          uses: { [terms.grantId]: { failedAttempts: value, used: false } },
        },
        2_000,
      ),
    ];
    for (const result of await Promise.allSettled(attempts)) {
      expect(result).toMatchObject({ reason: expect.any(InvalidRuleInputError) });
    }
  },
);

test("parallel guesses are all counted", async () => {
  const codes = checker(memoryStore());
  const results = await Promise.all(Array.from({ length: 20 }, () => codes.check(grant, wrong)));
  const outcomes = results.map(({ outcome }) => outcome);
  expect(outcomes.filter((outcome) => outcome === "WRONG_CODE")).toHaveLength(5);
  expect(outcomes.filter((outcome) => outcome === "LOCKED")).toHaveLength(15);
});

test("a code is accepted once across restarts", async () => {
  const store = memoryStore();
  expect((await checker(store).checkKeypad([grant], right)).outcome).toBe("ACCEPTED");
  expect((await checker(store).check(grant, right)).outcome).toBe("ALREADY_USED");
});

test("no outcome is given when the state cannot be saved, and the next check still runs", async () => {
  const store = memoryStore();
  let failing = true;
  const codes = checker({
    load: store.load,
    save: async (state) => {
      if (failing) throw new Error("disk full");
      await store.save(state);
    },
  });
  await expect(codes.check(grant, right)).rejects.toThrow("disk full");
  failing = false;
  expect((await codes.check(grant, right)).outcome).toBe("ACCEPTED");
});
