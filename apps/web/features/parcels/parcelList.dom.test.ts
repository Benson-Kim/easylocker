// @vitest-environment happy-dom
import { cleanup, screen, waitFor, within } from "@testing-library/react";
import { createElement, useState } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { button, lost, press, refused, setScreen, showPage, type } from "../../lib/testing/page";
import { noFilters } from "./model";
import { ParcelList } from "./ParcelList";
import type { ParcelListPort, ParcelPage, ParcelSummary, UnsentBooking } from "./port";
import type { ParcelListOptions } from "./useParcelList";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const load = vi.fn<ParcelListPort["load"]>();
const port: ParcelListPort = { load };
const parcel = (n: number, more: Partial<ParcelSummary> = {}): ParcelSummary => ({
  id: `p${n}`,
  trackingNumber: "4821709355128",
  recipientName: `Recipient ${n}`,
  destination: { kind: "locker", place: "Kisumu Mega Plaza" },
  status: "IN_LOCKER",
  deliveryUnconfirmed: false,
  payOnDelivery: { minor: 240_000, currency: "KES" },
  payOnDeliveryStatus: null,
  bookedAt: Date.parse("2026-12-22T07:00:00Z"),
  ...more,
});
const page = (more: Partial<ParcelPage> = {}): ParcelPage => ({
  asOf: Date.now(),
  parcels: [parcel(1)],
  nextCursor: null,
  ...more,
});
const waiting: UnsentBooking = {
  key: "d1",
  href: "/book?draft=d1",
  recipientName: "Faith Wanjiku",
  destination: { kind: "door", place: "Nyeri" },
  payOnDelivery: null,
  savedAt: Date.now(),
  state: "NOT_SENT",
};

function Page(options: Partial<ParcelListOptions>) {
  const [filters, onFilter] = useState(noFilters);
  const fixed = { port, unsent: [], online: true, canBook: true };
  return createElement(ParcelList, { ...fixed, ...options, filters, onFilter });
}
const open = (options: Partial<ParcelListOptions> = {}) => showPage(createElement(Page, options));
const asked = () => load.mock.calls.at(-1) ?? [];

beforeEach(() => {
  load.mockReset().mockResolvedValue(page());
  setScreen("phone");
});
afterEach(cleanup);

test("days the wrong way round are called that, not a spelling mistake", async () => {
  setScreen("wide");
  open();
  await screen.findByText("Recipient 1");
  load.mockResolvedValue(page({ parcels: [] }));
  type("Booked from", "2028-02-29");
  type("Booked until", "2028-02-01");
  expect(
    await screen.findByRole("heading", { name: "The two days are the wrong way round" }),
  ).toBeTruthy();
  expect(screen.queryByText(/spelling/)).toBeNull();
  const until = screen.getByLabelText("Booked until");
  expect(until.getAttribute("aria-invalid")).toBe("true");
  type("Booked until", "2028-02-29");
  expect(await screen.findByRole("heading", { name: "No parcel matches" })).toBeTruthy();
  expect(until.getAttribute("aria-invalid")).toBeNull();
});

describe("the parcel list", () => {
  test.each(["phone", "wide"] as const)(
    "shows every fact of a parcel on a %s screen",
    async (size) => {
      setScreen(size);
      open();
      const link = await screen.findByRole("link", { name: /Recipient 1|4821/ });
      expect(link.getAttribute("href")).toBe("/parcels/p1");
      for (const text of [
        /4821.7093.55128/,
        /Kisumu Mega Plaza/,
        /In locker/,
        /KES.2,400/,
        /22 December/,
      ]) {
        expect(screen.getAllByText(text).length).toBeGreaterThan(0);
      }
      expect(screen.getByText(/^As of \d\d:\d\d$/)).toBeTruthy();
    },
  );

  test("says it is loading", () => {
    load.mockReturnValue(new Promise(() => undefined));
    open();
    expect(screen.getByRole("status").textContent).toContain("Loading your parcels");
  });

  test("an empty list invites a first booking, and only if the person may book", async () => {
    load.mockResolvedValue(page({ parcels: [] }));
    open();
    expect(await screen.findByRole("heading", { name: "No parcels yet" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Book a parcel" })).toBeTruthy();
    cleanup();
    open({ canBook: false });
    await screen.findByRole("heading", { name: "No parcels yet" });
    expect(screen.queryByRole("link", { name: "Book a parcel" })).toBeNull();
  });

  test("an error shows the reference and can be tried again", async () => {
    load.mockRejectedValue(refused(500, "internal_error", { reference: "E7K4MQ29" }));
    open();
    expect(await screen.findByText(/E7K4.MQ29/)).toBeTruthy();
    load.mockResolvedValue(page());
    await press(button("Try again"));
    expect(await screen.findByText("Recipient 1")).toBeTruthy();
  });

  test("no permission names the role that gives it", async () => {
    load.mockRejectedValue(refused(403, "missing_permission", { givenByRole: "seller_admin" }));
    open();
    expect(await screen.findByText(/It comes with the role Seller administrator/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
  });

  test("offline still shows what is saved on this device", async () => {
    load.mockRejectedValue(lost());
    open({ online: false, unsent: [waiting] });
    expect(await screen.findByText("We could not reach our system")).toBeTruthy();
    expect(screen.getByText("Faith Wanjiku")).toBeTruthy();
    expect(screen.getByText(/Not a booking yet/)).toBeTruthy();
  });

  test("coming back online loads again by itself", async () => {
    const { rerender } = open({ online: false });
    await screen.findByText("Recipient 1");
    const before = load.mock.calls.length;
    const { pageElement } = await import("../../lib/testing/page");
    rerender(pageElement(createElement(Page, { online: true })));
    await waitFor(() => expect(load.mock.calls.length).toBeGreaterThan(before));
  });

  test("an old list says how old it is and offers a refresh", async () => {
    load.mockResolvedValue(page({ asOf: Date.now() - 32 * 60_000 }));
    open();
    expect(await screen.findByText(/This list is 32 minutes old/)).toBeTruthy();
    load.mockRejectedValue(lost());
    await press(button("Refresh"));
    expect(await screen.findByText("We could not refresh this list")).toBeTruthy();
    expect(screen.getByText("Recipient 1")).toBeTruthy();
  });
});

describe("what someone who cannot see the list hears", () => {
  const said = () => screen.getAllByRole("status")[0]?.textContent;

  test("is how many there are, and that nothing matches", async () => {
    let answer: (page: ParcelPage) => void = () => undefined;
    load.mockReturnValue(new Promise((resolve) => (answer = resolve)));
    open();
    expect(said()).toBe("Loading your parcels…");
    const region = screen.getAllByRole("status")[0];
    answer(page({ parcels: [parcel(1), parcel(2)], nextCursor: "next" }));
    await waitFor(() =>
      expect(said()).toBe("2 parcels on this page. There are more on the next page."),
    );
    expect(screen.getAllByRole("status")[0]).toBe(region);
    load.mockResolvedValue(page({ parcels: [] }));
    type("Find a parcel", "Wanjala");
    await press(button("Find"));
    await waitFor(() => expect(said()).toBe("No parcel matches “Wanjala”"));
  });

  test("clearing a search goes back to the search, which is empty again", async () => {
    load.mockResolvedValue(page({ parcels: [] }));
    open();
    await screen.findByRole("heading", { name: "No parcels yet" });
    cleanup();
    load.mockResolvedValue(page());
    open();
    await screen.findByRole("link", { name: /Recipient 1/ });
    load.mockResolvedValue(page({ parcels: [] }));
    type("Find a parcel", "Wanjala");
    await press(button("Find"));
    await screen.findByRole("heading", { name: "No parcel matches “Wanjala”" });
    load.mockResolvedValue(page());
    await press(button("Clear search and filters"));
    const box = screen.getByLabelText<HTMLInputElement>("Find a parcel");
    expect([document.activeElement, box.value]).toEqual([box, ""]);
  });
});

describe("finding a parcel", () => {
  test("a search goes to the server and starts from the first page", async () => {
    load.mockResolvedValue(page({ nextCursor: "c2" }));
    open();
    await screen.findByText("Recipient 1");
    await press(button("Next"));
    expect(asked()[1]).toBe("c2");
    type("Find a parcel", "Achieng");
    await press(button("Find"));
    expect(asked()[0]).toMatchObject({ search: "Achieng" });
    expect(asked()[1]).toBeNull();
  });

  test("what needs attention is one press away and can be undone", async () => {
    open();
    await screen.findByText("Recipient 1");
    load.mockResolvedValue(page({ parcels: [] }));
    await press(screen.getByRole("radio", { name: "Needs attention" }));
    expect(asked()[0]).toMatchObject({ needsAttention: true });
    expect(screen.getByRole<HTMLInputElement>("radio", { name: "Needs attention" }).checked).toBe(
      true,
    );
    expect(
      await screen.findByRole("heading", { name: "Nothing needs your attention" }),
    ).toBeTruthy();
    const [clear] = screen.getAllByRole("button", { name: "Clear search and filters" });
    if (clear) await press(clear);
    expect(asked()[0]).toEqual(noFilters);
  });

  test("a search without a match repeats what was typed", async () => {
    open();
    await screen.findByText("Recipient 1");
    load.mockResolvedValue(page({ parcels: [] }));
    type("Find a parcel", "Wanjala");
    await press(button("Find"));
    expect(
      await screen.findByRole("heading", { name: "No parcel matches “Wanjala”" }),
    ).toBeTruthy();
    expect(screen.getAllByRole("button", { name: "Clear search and filters" })).toHaveLength(1);
  });

  test("without a network the last list stays and cannot be searched", async () => {
    open({ online: false });
    await screen.findByText("Recipient 1");
    expect(screen.getByText(/Search and filters need a network/)).toBeTruthy();
    expect(button("Find").hasAttribute("disabled")).toBe(true);
    expect(button("Filter").hasAttribute("disabled")).toBe(true);
  });

  test("dates and destinations are sent as filters and counted", async () => {
    open();
    await screen.findByText("Recipient 1");
    await press(button("Filter"));
    type("Booked from", "2026-12-01");
    await press(screen.getByRole("checkbox", { name: "Locker" }));
    expect(asked()[0]).toMatchObject({ bookedFrom: "2026-12-01", destinations: ["LOCKER"] });
    expect(screen.getByText("Filter: 2 in use")).toBeTruthy();
  });

  test("on a phone every status is a box inside the sheet, and nothing opens over it", async () => {
    open({ startsFiltering: true });
    const sheet = within(await screen.findByRole("dialog"));
    await waitFor(() =>
      expect(document.activeElement).toBe(sheet.getByRole("button", { name: "Close" })),
    );
    const group = within(sheet.getByRole("group", { name: "Status" }));
    expect(group.getAllByRole("checkbox").length).toBeGreaterThan(10);
    expect(screen.queryByRole("combobox")).toBeNull();
    await press(group.getByRole("checkbox", { name: "In locker" }));
    await press(group.getByRole("checkbox", { name: "Out for delivery" }));
    expect(asked()[0]).toMatchObject({
      statuses: expect.arrayContaining(["IN_LOCKER", "OUT_FOR_DELIVERY"]),
    });
  });

  test("a filter the server refuses can still be changed", async () => {
    open();
    await screen.findByText("Recipient 1");
    load.mockRejectedValue(refused(422, "validation_failed"));
    await press(screen.getByRole("radio", { name: "Needs attention" }));
    expect(await screen.findByText("We could not load your parcels")).toBeTruthy();
    expect(button("Clear search and filters")).toBeTruthy();
  });

  test("paging follows the cursors and goes back the same way", async () => {
    load.mockImplementation(async (_, cursor) =>
      cursor === null
        ? page({ nextCursor: "c2" })
        : page({ parcels: [parcel(2)], nextCursor: null }),
    );
    open({ unsent: [waiting] });
    await screen.findByText("Recipient 1");
    expect(screen.getByText("Faith Wanjiku")).toBeTruthy();
    await press(button("Next"));
    expect(await screen.findByText("Recipient 2")).toBeTruthy();
    expect(screen.queryByText("Faith Wanjiku")).toBeNull();
    expect(button("Next").hasAttribute("disabled")).toBe(true);
    await press(button("Previous"));
    expect(await screen.findByText("Recipient 1")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "4" })).toBeNull();
  });
});

test.each(["phone", "wide"] as const)(
  "a %s shows what became of each payment, and a claim as unchecked",
  async (size) => {
    setScreen(size);
    load.mockResolvedValue(
      page({
        parcels: [
          parcel(1, { status: "AT_POINT", payOnDeliveryStatus: "CLAIMED_PAID" }),
          parcel(2, { payOnDeliveryStatus: "CONFIRMED" }),
          parcel(3, { status: "RETURNED", payOnDeliveryStatus: "CLAIMED_PAID" }),
        ],
      }),
    );
    open();
    expect(await screen.findByText("Seller confirmed")).toBeTruthy();
    for (const claim of screen.getAllByText("Buyer says paid: not checked")) {
      expect(claim.closest(".ant-tag")?.className).toMatch(/attention/);
    }
    // The third parcel has ended, so nobody waits for an answer about it.
    expect(screen.getAllByText("Check your own M-Pesa, then answer")).toHaveLength(1);
  },
);
