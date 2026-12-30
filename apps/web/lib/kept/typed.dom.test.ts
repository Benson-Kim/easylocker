// @vitest-environment happy-dom
import { beforeEach, describe, expect, test, vi } from "vitest";

import { mayHoldSecret } from "./longNumbers";

const NOW = Date.parse("2026-12-24T11:12:00Z");
const HOUR = 3_600_000;

/** A page that was dropped and loaded again: the memory is gone, the tab's storage is not. */
async function fresh() {
  vi.resetModules();
  return import("./typed");
}
const inStorage = () => JSON.stringify({ ...sessionStorage, ...localStorage });

beforeEach(() => {
  sessionStorage.clear();
  localStorage.clear();
});

describe("what somebody typed", () => {
  test("is in no storage while they work, and only for the way through the sign-in page", async () => {
    const kept = await fresh();
    kept.noteTyped("me", "problem:1:note", "Asked both of them.");
    expect(inStorage()).toBe("{}");
    expect(kept.heldFor("me", NOW)).toBeNull();
    expect(kept.holdTyped(NOW)).toBe(true);
    expect(inStorage()).toContain("Asked both of them.");
    kept.arrive("me", NOW);
    expect(inStorage()).toBe("{}");
    expect(kept.heldFor("me", NOW)?.steps).toEqual({ "problem:1:note": "Asked both of them." });
  });

  test("comes back when the phone dropped the page while the code was read", async () => {
    const before = await fresh();
    before.noteTyped("me", "problem:1:note", "Asked both of them.");
    before.holdTyped(NOW);
    const after = await fresh();
    expect(after.holdTyped(NOW)).toBe(true);
    expect(after.heldFor("me", NOW)?.steps["problem:1:note"]).toBe("Asked both of them.");
    expect(after.heldFor("me", NOW + 13 * HOUR)).toBeNull();
  });

  test("is never anybody else’s, in memory or in storage", async () => {
    for (const isDropped of [false, true]) {
      const before = await fresh();
      before.noteTyped("me", "problem:1:note", "Asked both of them.");
      before.holdTyped(NOW);
      const after = isDropped ? await fresh() : before;
      expect(after.heldFor("someone else", NOW)).toBeNull();
      after.arrive("someone else", NOW);
      expect(inStorage()).toBe("{}");
      expect(after.heldFor("me", NOW)).toBeNull();
    }
  });

  test.each([
    ["Call them on 0712 345 678"],
    ["Call them on +254\u00a0712\u00a0345\u00a0678"],
    ["The code is 482 913"],
    ["The code is 482913"],
    ["PIN A123456789Z"],
    ["ID 12345678"],
  ])("%j stays in memory and never reaches storage", async (text) => {
    const kept = await fresh();
    kept.noteTyped("me", "problem:1:note", text);
    kept.noteTyped("me", "problem:1:choice", "accepted");
    kept.holdTyped(NOW);
    expect(inStorage()).not.toMatch(/712|482|913|123456/);
    expect(kept.heldFor("me", NOW)?.steps["problem:1:note"]).toBe(text);
    const after = await fresh();
    expect(after.heldFor("me", NOW)).toMatchObject({
      isPart: true,
      steps: { "problem:1:choice": "accepted" },
    });
  });

  test("is not promised when nothing of it is left", async () => {
    const before = await fresh();
    before.noteTyped("me", "problem:1:note", "Call them on 0712 345 678");
    expect(before.holdTyped(NOW)).toBe(true);
    const after = await fresh();
    expect(after.holdTyped(NOW)).toBe(false);
    expect(after.heldFor("me", NOW)).toMatchObject({ isPart: true, steps: {} });
  });

  test("goes when they sign out themselves", async () => {
    const kept = await fresh();
    kept.noteTyped("me", "problem:1:note", "Asked both of them.");
    kept.forgetTyped();
    expect(kept.holdTyped(NOW)).toBe(false);
    expect(kept.heldFor("me", NOW)).toBeNull();
    expect(inStorage()).toBe("{}");
  });

  test("storage with anything else in it, or none at all, breaks nothing", async () => {
    for (const odd of ["{", "7", '{"personId":"me"}', '{"personId":"me","at":1,"steps":null}']) {
      sessionStorage.setItem("easylocker.typed", odd);
      expect((await fresh()).heldFor("me", NOW)).toBeNull();
    }
    const blocked = vi.spyOn(window, "sessionStorage", "get").mockImplementation(() => {
      throw new Error("blocked");
    });
    const kept = await fresh();
    kept.noteTyped("me", "a", "text");
    expect(kept.holdTyped(NOW)).toBe(true);
    kept.arrive("me", NOW);
    expect(kept.heldFor("me", NOW)?.steps.a).toBe("text");
    blocked.mockRestore();
  });
});

test("our own ids, dates and parcel numbers are no secret", () => {
  const id = "10000000-0000-4000-8000-000000000001";
  expect(mayHoldSecret({ id, day: "2027-01-31", reason: "Parcel 6923 2321 24075" })).toBe(false);
  expect(mayHoldSecret({ id, reason: "0712345678" })).toBe(true);
});
