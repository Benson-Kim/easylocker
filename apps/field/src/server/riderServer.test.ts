import type { VisitItem } from "@easylocker/contracts";
import { expect, test } from "vitest";

import { FakeClock, InstantTimer } from "../offline/testing/fakes";
import { knowsNoSuchAddress, says, saysLater } from "../offline/testing/says";
import { ApiClient } from "./apiClient";
import { RiderServer } from "./riderServer";

const ITEM: Partial<VisitItem> = {
  id: "v-1",
  parcel_id: "p-1",
  reason: "NOT_ANSWERING",
  arrived_at: "2026-12-24T07:02:00Z",
  ended_at: "2026-12-24T07:12:00Z",
  waited_ms: 300_000,
  calls: 1,
  distance_m: null,
  pay: "LOOK",
  paid_with: null,
  missing: ["WAIT", "CALLS"],
  decided_at: null,
  decided_because: null,
};

function serverThat(answer: (path: string) => Response) {
  const asked: string[] = [];
  const api = new ApiClient({
    address: "https://server.invalid",
    fetch: async (url) => {
      const { pathname, search } = new URL(String(url));
      asked.push(`${pathname}${search}`);
      return answer(pathname);
    },
    timer: new InstantTimer(new Set([20_000])),
    token: async () => "t",
  });
  return { asked, rider: new RiderServer({ api, clock: new FakeClock() }) };
}

type Item = Partial<VisitItem>;
const page = (...items: readonly Item[]) => says("GET /visits", { items, next_cursor: null });

test("a visit is read as the server has it, and nothing it does not say is made up", async () => {
  const { rider, asked } = serverThat(() =>
    page(ITEM, {
      ...ITEM,
      id: "v-2",
      arrived_at: null,
      waited_ms: null,
      calls: null,
      missing: null,
    }),
  );
  expect(await rider.list()).toMatchObject({
    state: "OK",
    value: [
      { arrivedAtMs: Date.UTC(2026, 11, 24, 7, 2), waitedMs: 300_000, missing: ["WAIT", "CALLS"] },
      { arrivedAtMs: null, waitedMs: null, calls: null, distanceM: null, missing: [] },
    ],
  });
  expect(asked).toEqual(["/visits?limit=50"]);
});

test("words of a later server become a question for a person, never a no", async () => {
  const later = { ...ITEM, reason: "FLOOD", pay: "HALF", missing: ["MOON", "SUN", "WAIT"] };
  const { rider } = serverThat(() => saysLater({ items: [later], next_cursor: null }));
  expect(await rider.list()).toMatchObject({
    value: [{ reason: "OTHER", pay: "LOOK", missing: ["OTHER", "WAIT"] }],
  });
});

test("an older server has no visits, and that is not a failure", async () => {
  const { rider } = serverThat(knowsNoSuchAddress);
  expect(await rider.list()).toEqual({ state: "NOT_AVAILABLE" });
  expect(await rider.terms()).toEqual({ state: "NOT_AVAILABLE" });
});

test.each([undefined, null, "8", -1, 1.5])("a term of %s is not used", async (wait_ms) => {
  const terms = { wait_ms, calls: 3, seller_answer_ms: 900_000, near_m: 300 };
  const { rider } = serverThat(() => saysLater(terms));
  expect((await rider.terms()).state).toBe("FAILED");
});
