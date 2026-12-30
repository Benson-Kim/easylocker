// @vitest-environment happy-dom
import { cleanup, render, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { refused } from "../../lib/testing/page";
import { COLLEAGUE, ME, staffElement } from "../../lib/testing/staff";
import { samplePermissions } from "../demo/samplePermissions";
import { dashboardAdapter } from "./adapter";
import { Dashboard } from "./Dashboard";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/dashboard",
}));
afterEach(cleanup);

const as_of = "2026-12-24T08:00:00Z";
const created_at = "2026-12-24T06:00:00Z";
const none = { as_of, items: [], next_cursor: null };
const approval = (requested_by: string, status = "open") => ({ created_at, requested_by, status });

function reading(answers: (path: string, query: Record<string, unknown>) => object) {
  const read = vi.fn(async (path: string, _: AbortSignal, query: Record<string, unknown> = {}) =>
    answers(path, query),
  );
  return { read, api: { read, write: vi.fn() } as unknown as ApiClient };
}
const signal = () => new AbortController().signal;

test("counts what waits for this person, not their own requests nor those that ran out", async () => {
  const { api } = reading((path) =>
    path === "/approvals"
      ? { ...none, items: [approval(ME), approval(COLLEAGUE), approval(COLLEAGUE, "lapsed")] }
      : none,
  );
  const reader = { personId: ME, permissions: ["approvals.decide"] };
  const { counts } = await dashboardAdapter(api, reader).load(signal());
  expect(counts).toEqual([
    { of: "approvals", count: 1, hasMore: false, oldestAt: Date.parse(created_at) },
  ]);
});

test("asks only for the lists this person may read", async () => {
  const { api, read } = reading(() => none);
  await dashboardAdapter(api, { personId: ME, permissions: samplePermissions.maintenance }).load(
    signal(),
  );
  expect(new Set(read.mock.calls.map(([path]) => path))).toEqual(new Set(["/locations"]));
});

test("a list that could not be read is not known, never none, and a full page is said to be more", async () => {
  const { api } = reading((path) => {
    if (path === "/devices") throw refused(503, "unavailable");
    return path === "/sellers"
      ? { as_of, items: Array.from({ length: 50 }, () => ({ created_at })), next_cursor: "more" }
      : none;
  });
  const reader = { personId: ME, permissions: ["devices.read", "organisations.review"] };
  render(
    staffElement(createElement(Dashboard, { port: dashboardAdapter(api, reader) }), {
      role: "operations",
    }),
  );
  expect(await screen.findByText("50+")).toBeTruthy();
  expect(screen.getAllByText("Could not be counted. This does not mean none.")).toHaveLength(3);
  expect(screen.queryByText("Nothing waits for a person")).toBeNull();
  expect(screen.queryByText(/^Oldest/)).toBeNull();
});

test("too few people in a team are said before the first real parcel, and an unread answer is not enough people", async () => {
  const team = (name: string, people: number) => ({
    ...{ team: name, people, needed: 3, is_enough: people >= 3 },
  });
  let teams: object | null = { as_of, items: [team("support", 2), team("operations", 3)] };
  const { api } = reading((path) => {
    if (path !== "/staff-teams") return none;
    if (teams === null) throw refused(503, "unavailable");
    return teams;
  });
  const reader = { personId: ME, permissions: ["staff.approve"] };
  const show = () =>
    render(
      staffElement(createElement(Dashboard, { port: dashboardAdapter(api, reader) }), {
        role: "operations",
      }),
    );
  show();
  expect(await screen.findByText("Support has 2 of 3 people")).toBeTruthy();
  expect(screen.getByText(/^With two people, nobody can lift this hold/)).toBeTruthy();
  expect(screen.queryByText(/^Operations has/)).toBeNull();
  cleanup();
  teams = null;
  show();
  expect(await screen.findByText(/^We could not read whether every team/)).toBeTruthy();
});
