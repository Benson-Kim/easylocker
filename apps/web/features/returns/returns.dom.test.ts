// @vitest-environment happy-dom
import { cleanup, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { createTranslator } from "../../lib/i18n/translate";
import { button, lost, press, refused, setScreen, showPage } from "../../lib/testing/page";
import { returnsAdapter } from "./adapter";
import { returnRow } from "./model";
import type { ReturnedParcel, ReturnPage, ReturnsPort } from "./port";
import { Returns } from "./Returns";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const parcel = (more: Partial<ReturnedParcel> = {}): ReturnedParcel => ({
  id: "p1",
  trackingNumber: "4821709355128",
  recipientName: "Mercy Chebet",
  status: "RETURNING",
  reason: null,
  place: null,
  ...more,
});
const page = (more: Partial<ReturnPage> = {}): ReturnPage => ({
  asOf: Date.now(),
  parcels: [parcel()],
  nextCursor: null,
  ...more,
});
const load = vi.fn<ReturnsPort["load"]>();
const open = (online = true) => showPage(createElement(Returns, { port: { load }, online }));

beforeEach(() => {
  load.mockReset().mockResolvedValue(page());
  setScreen("phone");
});
afterEach(cleanup);

test("a reason nobody sent is left out, unless the status has only one", () => {
  const words = createTranslator("en");
  expect(returnRow(parcel(), words).why).toBe("");
  expect(returnRow(parcel({ status: "EXPIRED" }), words).why).toBe("Not collected in time");
  expect(returnRow(parcel({ reason: "REFUSED" }), words).why).toBe("The recipient refused it");
});

test.each(["phone", "wide"] as const)("a %s shows what to do for each parcel", async (size) => {
  setScreen(size);
  load.mockResolvedValue(page({ parcels: [parcel({ place: "Nakuru hub" })] }));
  open();
  expect(await screen.findByText("Mercy Chebet")).toBeTruthy();
  expect(screen.getByText(/Be ready to receive it/)).toBeTruthy();
  expect(screen.getByText(/Nakuru hub/)).toBeTruthy();
  expect(screen.getByRole("link", { name: /4821/ }).getAttribute("href")).toBe("/parcels/p1");
});

test("another view asks the server again from the first page", async () => {
  open();
  await screen.findByText("Mercy Chebet");
  expect(load.mock.calls.at(-1)?.slice(0, 2)).toEqual(["coming", null]);
  load.mockResolvedValue(page({ parcels: [] }));
  await press(screen.getByRole("radio", { name: "Returned" }));
  expect(load.mock.calls.at(-1)?.slice(0, 2)).toEqual(["returned", null]);
  expect(await screen.findByRole("heading", { name: "Nothing has been returned" })).toBeTruthy();
  expect(screen.getByRole("radio", { name: "All" })).toBeTruthy();
});

test("says it is loading", () => {
  load.mockReturnValue(new Promise(() => undefined));
  open();
  expect(screen.getByRole("status").textContent).toContain("Loading your returns");
});

test("an error can be quoted and tried again", async () => {
  load.mockRejectedValue(refused(500, "internal_error", { reference: "E7K4MQ29" }));
  open();
  expect(await screen.findByText(/E7K4.MQ29/)).toBeTruthy();
  load.mockResolvedValue(page());
  await press(button("Try again"));
  expect(await screen.findByText("Mercy Chebet")).toBeTruthy();
});

test("no permission names the role that gives it", async () => {
  load.mockRejectedValue(refused(403, "missing_permission", { givenByRole: "seller_admin" }));
  open();
  expect(await screen.findByText(/It comes with the role Seller administrator/)).toBeTruthy();
});

test("without a network the last list stays, and with none it says so", async () => {
  open(false);
  await screen.findByText("Mercy Chebet");
  expect(screen.getByText("This is the list as we last saw it.")).toBeTruthy();
  cleanup();
  load.mockRejectedValue(lost());
  open(false);
  expect(await screen.findByText("We could not reach our system")).toBeTruthy();
});

test("an old list says so", async () => {
  load.mockResolvedValue(page({ asOf: Date.now() - 3 * 60 * 60_000 }));
  open();
  expect(await screen.findByText(/This is 3 hours old/)).toBeTruthy();
});

test("the adapter asks for returns only, and drops what it does not know", async () => {
  const item = { id: "p1", tracking_number: "4821709355128", recipient_name: "Mercy" };
  const parcels = vi.fn(async () => ({
    as_of: "2026-12-24T11:12:00Z",
    next_cursor: null,
    items: [
      { ...item, status: "EXPIRED" },
      { ...item, status: "DELIVERED" },
    ],
  }));
  const port = returnsAdapter({ parcels } as unknown as ApiClient);
  const answer = await port.load("coming", "c2", new AbortController().signal);
  expect(parcels).toHaveBeenCalledWith(
    { limit: 25, cursor: "c2", status: ["EXPIRED", "RETURNING", "IN_CUSTODY"] },
    expect.any(AbortSignal),
  );
  expect(answer.parcels).toEqual([expect.objectContaining({ status: "EXPIRED", reason: null })]);
});
