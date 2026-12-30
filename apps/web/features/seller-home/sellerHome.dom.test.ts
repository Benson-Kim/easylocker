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
  claims: { count: 2, amount: { minor: 445_000, currency: "KES" }, isMore: false },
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
    const claims = screen.getByRole("link", { name: /2 buyers say they paid you KES.4,450/ });
    expect(claims.getAttribute("href")).toBe("/pay-on-delivery");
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
    load.mockRejectedValue(refused(500, "internal_error", { reference: "E7K4MQ29" }));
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
    expect(await screen.findByText(/It comes with the role Seller administrator/)).toBeTruthy();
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

describe("the adapter", () => {
  const as_of = "2026-12-24T11:12:00Z";
  const signal = new AbortController().signal;
  const page = (items: object[] = [], next_cursor: string | null = null) =>
    vi.fn(async () => ({ as_of, items, next_cursor }));
  const till = (number: string | null) => vi.fn(async () => ({ till: number }));
  const reader = { answersPayments: true, seesTill: true };
  const read = (api: object, who = reader) => sellerHomeAdapter(api as ApiClient, who).load(signal);
  const claim = (amount: string) => ({ amount, currency: "KES" });

  test("asks a new seller's till and no payments, and invents no number", async () => {
    const [parcels, payments] = [page(), page()];
    const answer = await read({ parcels, payments, till: till("000000") });
    expect(parcels).toHaveBeenCalledWith({ limit: 1 }, signal);
    expect(payments).not.toHaveBeenCalled();
    expect(answer).toEqual({
      asOf: Date.parse(as_of),
      hasParcels: false,
      counts: null,
      feeBalance: null,
      till: { number: "000000" },
    });
    expect((await read({ parcels, till: till(null) })).till).toBeNull();
  });

  test("keeps the till's number from whoever may not change it", async () => {
    const who = { ...reader, seesTill: false };
    const answer = await read({ parcels: page(), till: till("000000") }, who);
    expect(answer.till).toEqual({ number: null });
  });

  test("adds up what buyers say they paid, and says when there are more", async () => {
    const parcels = page([{}]);
    const payments = page([claim("3500.00"), claim("950.50")], "next");
    const { claims } = await read({ parcels, payments });
    expect(payments).toHaveBeenCalledWith({ status: ["CLAIMED_PAID"], limit: 25 }, signal);
    expect(claims).toEqual({
      count: 2,
      isMore: true,
      amount: { minor: 445_050, currency: "KES" },
    });
  });

  test("home still opens when payments or the till cannot be read", async () => {
    const down = vi.fn(() => Promise.reject(lost()));
    expect((await read({ parcels: page([{}]), payments: down })).claims).toBeNull();
    expect("till" in (await read({ parcels: page(), till: down }))).toBe(false);
  });

  test("payments are not asked for whoever may not answer them", async () => {
    const payments = page();
    const who = { ...reader, answersPayments: false };
    expect("claims" in (await read({ parcels: page([{}]), payments }, who))).toBe(false);
    expect(payments).not.toHaveBeenCalled();
  });
});

test.each([
  [{ count: 25, amount: { minor: 100, currency: "KES" }, isMore: true }, /More than 25 buyers/],
  [null, "See who says they paid you"],
])("claims that are not all known never read as none", async (claims, words) => {
  load.mockResolvedValue(summary({ claims }));
  open();
  const link = await screen.findByRole("link", { name: words });
  expect(link.getAttribute("href")).toBe("/pay-on-delivery");
});

test("a new administrator is led to the till, and staff hear who sets it", async () => {
  load.mockResolvedValue(summary({ hasParcels: false, till: null }));
  open();
  const way = await screen.findByRole("link", { name: "Set the till" });
  expect(way.getAttribute("href")).toBe("/organisation/till");
  cleanup();
  open({ seller: { ...seller, isAdministrator: false } });
  await screen.findByRole("heading", { name: /Set your till/ });
  expect(screen.queryByRole("link", { name: "Set the till" })).toBeNull();
});
