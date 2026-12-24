import { describe, expect, test } from "vitest";

import { freshness } from "./freshness";
import { syncNotices, type SyncState, unsentCount } from "./syncNotices";

const MINUTE = 60_000;
const NOW = Date.parse("2026-12-24T11:12:00Z");

describe("freshness", () => {
  const ageOf = (minutes: number) =>
    freshness({ at: NOW - minutes * MINUTE, now: NOW, staleAfter: 15 * MINUTE });

  test("turns stale only after the limit", () => {
    expect(ageOf(15)).toEqual({ kind: "fresh" });
    expect(ageOf(16)).toMatchObject({ kind: "stale" });
  });

  test.each([
    [32, "asOf.ageMinutes", 32],
    [125, "asOf.ageHours", 2],
    [3 * 24 * 60, "asOf.ageDays", 3],
  ])("%i minutes", (minutes, message, count) => {
    expect(ageOf(minutes)).toEqual({ kind: "stale", age: { message, count } });
  });

  test("a server time ahead of this device is fresh, and no limit is never stale", () => {
    expect(ageOf(-10)).toEqual({ kind: "fresh" });
    expect(freshness({ at: 0, now: NOW, staleAfter: undefined })).toEqual({ kind: "fresh" });
  });
});

describe("sync notices", () => {
  const settled: SyncState = {
    online: true,
    waiting: 0,
    sending: null,
    sent: null,
    refused: null,
    noReply: 0,
    lastSyncedAt: NOW,
  };
  const refused = { count: 1, fix: "other", reference: "E9TR4KWB" } as const;
  const kinds = (change: Partial<SyncState>) =>
    syncNotices({ ...settled, ...change }).map(({ kind }) => kind);

  test("each of the six states", () => {
    expect(kinds({})).toEqual([]);
    expect(kinds({ online: false })).toEqual(["offlineNothingWaiting"]);
    expect(kinds({ online: false, waiting: 2 })).toEqual(["offlineWaiting"]);
    expect(kinds({ sending: { done: 1, total: 2 } })).toEqual(["sending"]);
    expect(kinds({ sent: { count: 2, at: NOW } })).toEqual(["sent"]);
    expect(kinds({ refused })).toEqual(["refused"]);
    expect(kinds({ noReply: 1 })).toEqual(["noReply"]);
  });

  test("being offline does not hide a refusal or a missing reply", () => {
    expect(kinds({ online: false, waiting: 1, refused, noReply: 1 })).toEqual([
      "offlineWaiting",
      "refused",
      "noReply",
    ]);
  });

  test("never says all sent while something is not", () => {
    const sent = { count: 2, at: NOW };
    expect(kinds({ sent, waiting: 1 })).toEqual([]);
    expect(kinds({ sent, noReply: 1 })).toEqual(["noReply"]);
  });

  test("signing out counts everything that lives only here", () => {
    const sending = { done: 1, total: 3 };
    expect(unsentCount({ ...settled, waiting: 2, sending, refused, noReply: 1 })).toBe(6);
    expect(unsentCount(settled)).toBe(0);
  });
});
