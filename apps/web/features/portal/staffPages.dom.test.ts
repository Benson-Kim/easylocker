// @vitest-environment happy-dom
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { createElement, type ReactElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { findRoute, hasOnlyKnownQuery } from "../../lib/bff/routes";
import { button, pageElement, setScreen } from "../../lib/testing/page";
import { samplePermissions } from "../demo/samplePermissions";
import { ApprovalsPage } from "./ApprovalPages";
import { DashboardPage } from "./DashboardPage";
import { FindPage } from "./FindPage";
import { HomePage } from "./HomePage";
import { ParcelPage } from "./ParcelPage";
import { Portal } from "./Portal";
import { ProblemsPage } from "./ProblemPages";

const router = { push: vi.fn(), replace: vi.fn() };
vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => router,
  usePathname: () => "/problems",
}));

const OPERATOR = "11111111-1111-4111-8111-111111111111";
const ME = "10000000-0000-4000-8000-000000000001";
const COLLEAGUE = "20000000-0000-4000-8000-000000000002";
const PARCEL = "33333333-3333-4333-8333-333333333333";
const as_of = "2026-12-24T08:00:00Z";

let permissions: readonly string[];
let asked: string[];

/** What the browser asks this site for. Every path has to be one that the proxy lets through. */
const fetched = vi.fn<typeof fetch>(async (input, init) => {
  const url = new URL(String(input), "https://web.example");
  const path = url.pathname.replace(/^\/api/, "");
  asked.push(`${path}${url.search}`);
  const route = findRoute(init?.method ?? "GET", path);
  if (!route || !hasOnlyKnownQuery(route, url.searchParams)) throw new Error(`No way to ${path}`);
  const answer =
    path === "/session"
      ? {
          as_of,
          person: { id: ME, full_name: "Lydia Chebet" },
          active_organisation_id: OPERATOR,
          organisations: [
            { id: OPERATOR, name: "Mfano", kind: "operator", status: "active", roles: ["support"] },
          ],
          invitations: [],
          permissions,
        }
      : path === "/approvals"
        ? {
            as_of,
            next_cursor: null,
            items: [ME, COLLEAGUE, COLLEAGUE].map((requested_by, index) => ({
              id: `a-${index}`,
              ...{ version: 1, kind: "extra_code", subject_id: "g", reason: "r", status: "open" },
              ...{ requested_by, created_at: as_of, expires_at: "2100-01-01T00:00:00Z" },
              ...{ decided_by: null, decided_at: null, used_at: null },
            })),
          }
        : path === "/setting-requests"
          ? {
              as_of,
              next_cursor: null,
              items: [ME, COLLEAGUE].map((requested_by, index) => ({
                ...{ id: `s-${index}`, version: 1, name: "grants.max_tries", value: 6 },
                ...{ organisation_id: null, location_id: null, setting_version: 0 },
                ...{ effective_from: null, reason: "r", status: "open", requested_by },
                ...{ created_at: as_of, expires_at: "2100-01-01T00:00:00Z" },
                ...{ decided_by: null, decided_at: null },
              })),
            }
          : { as_of, items: [], next_cursor: null, pay_on_delivery_available: false };
  return new Response(JSON.stringify(answer), { status: 200 });
});

async function open(page: ReactElement) {
  await act(async () => {
    render(pageElement(createElement(Portal, null, page)));
    await Promise.resolve();
  });
  await screen.findAllByRole("navigation", { name: "Main menu" });
}

beforeEach(() => {
  setScreen("wide");
  router.push.mockClear();
  router.replace.mockClear();
  permissions = samplePermissions.support;
  asked = [];
  vi.stubGlobal("fetch", fetched);
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

describe("our own staff in the portal", () => {
  test("the menu says how many requests of colleagues wait, and leads only to pages that exist", async () => {
    await open(createElement(ProblemsPage, { query: {} }));
    const menu = within(screen.getAllByRole("navigation", { name: "Main menu" })[0] as HTMLElement);
    expect(await menu.findByText("2 wait for you")).toBeTruthy();
    expect(menu.getAllByRole("link").map((link) => link.textContent)).toEqual([
      "Problems",
      "Parcels",
      "Approvals2 2 wait for you",
      "Devices",
      "Notifications",
    ]);
  });

  test("an administrator answers about settings, and is asked nothing about parcels", async () => {
    permissions = samplePermissions.system_admin;
    await open(createElement(ApprovalsPage, { query: { about: "settings" } }));
    expect(await screen.findAllByText("Change “Wrong tries that lock one code”")).toHaveLength(2);
    const groups = within(screen.getByRole("group", { name: "About what" })).getAllByRole("button");
    expect(groups.map((one) => one.textContent)).toEqual(["People", "Settings"]);
    expect((await screen.findAllByText("1 waits for you")).length).toBeGreaterThan(0);
    expect(asked.filter((path) => /^\/(approvals|activation-requests)/.test(path))).toEqual([]);
  });

  test.each([
    ["support", "/problems"],
    ["operations", "/dashboard"],
    ["system_admin", "/dashboard"],
  ] as const)("%s start at %s", async (role, path) => {
    permissions = samplePermissions[role];
    await open(createElement(HomePage));
    await waitFor(() => expect(router.replace).toHaveBeenCalledWith(path));
  });

  test("an administrator’s home page counts what waits, and asks for nothing about parcels", async () => {
    permissions = samplePermissions.system_admin;
    await open(createElement(DashboardPage));
    expect(await screen.findByText("Changes of settings wait for you")).toBeTruthy();
    expect(screen.getByText("Things to know about colleagues")).toBeTruthy();
    expect(asked).toContain("/staff-notices?limit=50&seen=false");
    expect(asked.filter((path) => /^\/(parcels|custody|approvals|devices)/.test(path))).toEqual([]);
  });

  test.each([
    ["the dashboard", createElement(DashboardPage), "You cannot open Dashboard"],
    ["sellers’ staff at approvals", createElement(ApprovalsPage, { query: {} }), null],
  ])("%s asks for nothing without the permission", async (_, page, title) => {
    permissions = title ? samplePermissions.support : ["parcels.read", "parcels.book"];
    await open(page);
    expect(await screen.findByText(title ?? "You cannot open Approvals")).toBeTruthy();
    const others = asked.filter((path) => !/^\/(session|approvals)/.test(path));
    expect(others).toEqual([]);
    if (!title) expect(asked.filter((path) => path.startsWith("/approvals"))).toEqual([]);
  });

  test("what is typed in the top bar is searched, and never gets into the address", async () => {
    await open(createElement(FindPage));
    const field = within(screen.getByRole("banner")).getByRole("searchbox");
    fireEvent.change(field, { target: { value: "0700 000 412" } });
    await act(async () => {
      fireEvent.submit(field);
      await Promise.resolve();
    });
    expect(router.push).toHaveBeenCalledExactlyOnceWith("/find");
    await waitFor(() => expect(asked.some((path) => path.startsWith("/parcels?"))).toBe(true));
    const everyAddress = JSON.stringify([...router.push.mock.calls, ...router.replace.mock.calls]);
    expect(everyAddress).not.toMatch(/700|412/);
    expect(JSON.stringify({ ...localStorage, ...sessionStorage })).not.toMatch(/0700|412/);
  });

  test("a seller sees no search of ours and keeps their own page of a parcel", async () => {
    permissions = ["parcels.read", "parcels.book"];
    await open(createElement(ParcelPage, { parcelId: PARCEL }));
    expect(screen.queryByRole("search")).toBeNull();
    expect(asked.some((path) => path.includes("access-grants"))).toBe(false);
    expect(screen.queryByRole("button", { name: "Find" })).toBeNull();
    expect(button("Sign out")).toBeTruthy();
  });
});

describe("what the proxy lets through for staff", () => {
  test.each([
    ["GET", `/custody-exceptions/${PARCEL}`],
    ["POST", `/sellers/${PARCEL}/documents/${PARCEL}/accept`],
    ["GET", "/settings/pickup.staffed_window_hours/history"],
    ["PUT", "/settings/pickup.staffed_window_hours"],
  ])("%s %s", (method, path) => {
    expect(findRoute(method, path)?.session).toBe("uses");
  });

  test.each([
    ["POST", "/device-events"],
    ["POST", "/devices"],
    ["GET", "/settings/..%2Fsession"],
    ["GET", "/settings/PICKUP.X"],
    ["DELETE", `/devices/${PARCEL}`],
    ["POST", `/custody-exceptions/${PARCEL}/anything`],
    ["PUT", `/seller-limits/${PARCEL}`],
  ])("not %s %s", (method, path) => {
    expect(findRoute(method, path)).toBeNull();
  });
});
