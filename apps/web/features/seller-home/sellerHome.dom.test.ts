// @vitest-environment happy-dom
import { cleanup, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { createTranslator } from "../../lib/i18n/translate";
import { button, lost, press, refused, setScreen, showPage } from "../../lib/testing/page";
import { sellerHomeAdapter } from "./adapter";
import { firstTasks, homeScreen, type Seller } from "./model";
import type { HomeSummary, SellerHomePort } from "./port";
import { SellerHome } from "./SellerHome";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const summary = (more: Partial<HomeSummary> = {}): HomeSummary => ({
  asOf: Date.now(),
  hasParcels: true,
  counts: { needsAttention: 5, inTransit: 12, waiting: 4, deliveredThisWeek: 9 },
  feeBalance: { minor: 124_000, currency: "KES" },
  claims: { count: 2, amount: { minor: 445_000, currency: "KES" } },
  ...more,
});
const uncounted = { counts: null, feeBalance: null, claims: null };
const seller: Seller = {
  status: "active",
  canBook: true,
  isAdministrator: true,
  registrationHref: "/registration",
};
const words = createTranslator("en");

describe("what the page says", () => {
  test("a new seller has things to do, and the till only when the server knows of one", () => {
    const states = (more: Partial<HomeSummary>, who: Partial<Seller> = {}) =>
      firstTasks(summary(more), { ...seller, ...who }, words).map(({ id, state }) => [id, state]);
    expect(states(uncounted, { status: "pending" })).toEqual([
      ["registration", "waiting"],
      ["firstParcel", "notYet"],
    ]);
    expect(states({ ...uncounted, till: null })).toEqual([
      ["registration", "done"],
      ["till", "toDo"],
      ["firstParcel", "toDo"],
    ]);
    expect(states(uncounted, { status: "suspended" })[0]).toEqual(["registration", "needsYou"]);
  });

  test("nobody is offered a step that is not theirs or not open yet", () => {
    const pending = { ...seller, status: "pending" };
    const [registration, parcel] = firstTasks(summary(uncounted), pending, words);
    expect([registration?.href, parcel?.href]).toEqual(["/registration", null]);
    const staff = firstTasks(summary(uncounted), { ...pending, isAdministrator: false }, words);
    expect(staff[0]).toMatchObject({ href: null, body: expect.stringMatching(/administrator/) });
  });

  test("a group without a count is a link that promises no number and no week", () => {
    const { tiles } = homeScreen(summary(uncounted), seller, words);
    expect(tiles.map(({ value }) => value)).toEqual([null, null, null, null]);
    expect(tiles.at(-1)?.label).toBe("Delivered");
    expect(homeScreen(summary(), seller, words).tiles.at(-1)?.label).toBe("Delivered this week");
  });

  test("old parcels and nothing moving is not the same as being new", () => {
    const zero = { needsAttention: 0, inTransit: 0, waiting: 0, deliveredThisWeek: 0 };
    expect(homeScreen(summary({ counts: zero }), seller, words).kind).toBe("quiet");
    expect(homeScreen(summary({ hasParcels: false }), seller, words).kind).toBe("first");
    expect(homeScreen(summary(uncounted), seller, words).kind).toBe("daily");
  });
});

const load = vi.fn<SellerHomePort["load"]>();
const open = (more: { online?: boolean; drafts?: number; seller?: Seller } = {}) =>
  showPage(createElement(SellerHome, { port: { load }, online: true, drafts: 0, seller, ...more }));

beforeEach(() => {
  load.mockReset().mockResolvedValue(summary());
  setScreen("phone");
});
afterEach(cleanup);

describe("the home page", () => {
  test("each number leads to the parcels it counts", async () => {
    open({ drafts: 2 });
    const link = await screen.findByRole("link", { name: /5.*Need attention/ });
    expect(link.getAttribute("href")).toBe("/parcels?show=attention");
    expect(screen.getByRole("link", { name: /4.*Waiting/ }).getAttribute("href")).toBe(
      "/parcels?show=waiting",
    );
    expect(screen.getByText(/KES.1,240/)).toBeTruthy();
    expect(screen.getByText("2 drafts on this phone are waiting to be sent.")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Book a parcel" })).toBeTruthy();
    const claims = screen.getByRole("link", { name: /2 recipients say they paid you KES.4,450/ });
    expect(claims.getAttribute("href")).toBe("/parcels?show=attention");
    expect(screen.getByText(/^As of/)).toBeTruthy();
  });

  test("says it is loading", () => {
    load.mockReturnValue(new Promise(() => undefined));
    open();
    expect(screen.getByRole("status").textContent).toContain("Loading your numbers");
  });

  test("a new seller sees what to do first", async () => {
    load.mockResolvedValue(summary({ ...uncounted, hasParcels: false }));
    open({ seller: { ...seller, status: "pending" } });
    expect(await screen.findByText("Get ready to send")).toBeTruthy();
    expect(screen.getByText("0 of 2 done")).toBeTruthy();
    expect(screen.getByText("Waiting for us")).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Book a parcel" })).toBeNull();
  });

  test("nothing on the way still leads to the old parcels", async () => {
    const zero = { needsAttention: 0, inTransit: 0, waiting: 0, deliveredThisWeek: 0 };
    load.mockResolvedValue(summary({ counts: zero }));
    open();
    expect(await screen.findByText("Nothing on the way")).toBeTruthy();
    expect(screen.getByRole("link", { name: "See old parcels" })).toBeTruthy();
  });

  test("an error can be quoted and tried again, and drafts stay in reach", async () => {
    load.mockRejectedValue(refused(500, "internal", { reference: "E7K4MQ29" }));
    open({ drafts: 1 });
    expect(await screen.findByText(/E7K4.MQ29/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Go to Drafts" })).toBeTruthy();
    load.mockResolvedValue(summary());
    await press(button("Try again"));
    expect(await screen.findByText("In transit")).toBeTruthy();
  });

  test("no permission names the role that gives it", async () => {
    load.mockRejectedValue(refused(403, "missing_permission", { givenByRole: "seller_admin" }));
    open();
    expect(await screen.findByText(/It comes with the role Seller manager/)).toBeTruthy();
  });

  test("without a network the numbers are said to be old", async () => {
    open({ online: false });
    expect(await screen.findByText(/numbers as we last saw them/)).toBeTruthy();
  });

  test("old numbers say how old, and a refresh that fails keeps them", async () => {
    load.mockResolvedValue(summary({ asOf: Date.now() - 32 * 60_000 }));
    open();
    expect(await screen.findByText(/This is 32 minutes old/)).toBeTruthy();
    load.mockRejectedValue(lost());
    await press(button("Refresh"));
    expect(await screen.findByText("We could not refresh this page")).toBeTruthy();
    expect(screen.getByText("12")).toBeTruthy();
  });
});

test("the adapter asks for one parcel and invents no number", async () => {
  const parcels = vi.fn(async () => ({
    as_of: "2026-12-24T11:12:00Z",
    items: [],
    next_cursor: null,
  }));
  const port = sellerHomeAdapter({ parcels } as unknown as ApiClient);
  const answer = await port.load(new AbortController().signal);
  expect(parcels).toHaveBeenCalledWith({ limit: 1 }, expect.any(AbortSignal));
  expect(answer).toEqual({
    asOf: Date.parse("2026-12-24T11:12:00Z"),
    hasParcels: false,
    ...uncounted,
  });
});
