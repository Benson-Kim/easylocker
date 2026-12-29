// @vitest-environment happy-dom
import { cleanup, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import type { Language } from "../../lib/i18n/translate";
import { button, lost, press, refused, setScreen, showPage } from "../../lib/testing/page";
import { buyerLinkAdapter } from "./adapter";
import { BuyerLinkMaker } from "./BuyerLink";
import type { BuyerLinkPort } from "./port";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const TOKEN = "k3J9x_aaaaaaaaaaaaaaaaaaaaaaa-zz";
const PHONE = "+254712000419";
const NUMBER = "4821709355128";
const answered = (more: object = {}) =>
  ({
    parcel: async () => ({
      as_of: new Date().toISOString(),
      tracking_number: NUMBER,
      status: "IN_TRANSIT",
      contents: "Two dresses, call 0712000419",
      recipient: { name: "Achieng 0712 000 419", phone: PHONE, email: null },
      ...more,
    }),
    makeBuyerLink: async () => ({
      link_token: TOKEN,
      expires_at: "2027-01-28T10:00:00Z",
    }),
  }) as unknown as ApiClient;

const make = vi.fn<BuyerLinkPort["make"]>();
const open = async (more: object = {}, online = true, language: Language = "en") => {
  const { load } = buyerLinkAdapter(answered(more));
  const page = showPage(
    createElement(BuyerLinkMaker, { port: { load, make }, parcelId: "p1", online }),
    language,
  );
  await screen.findByRole("heading", { level: 1 });
  return page;
};

beforeEach(() => {
  make.mockReset().mockResolvedValue({ token: TOKEN, worksUntil: Date.parse("2027-01-28") });
  setScreen("phone");
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

test("a picture of the page holds neither the parcel's number nor the buyer's phone", async () => {
  await open();
  const maker = await screen.findByRole("button", { name: "Make the link" });
  expect(screen.getByText("Achieng")).toBeTruthy();
  expect(screen.getByText("Two dresses")).toBeTruthy();
  await press(maker);
  const all = (document.body.textContent ?? "").replaceAll(/\s/g, "");
  expect(all).toContain(TOKEN);
  expect(all).not.toMatch(/55128|419|712000/);
});

test("no link is made before the seller asks, and the message names nobody", async () => {
  await open();
  const maker = await screen.findByRole("button", { name: "Make the link" });
  expect(make).not.toHaveBeenCalled();
  await press(maker);
  expect(
    screen.getByText(
      `You can follow your parcel here: ${window.location.origin}/my-parcel/open/${TOKEN}`,
    ),
  ).toBeTruthy();
  expect(screen.getByText(/It works until 28/)).toBeTruthy();
  expect(button("Copy")).toBeTruthy();
  expect(document.activeElement?.textContent).toContain("Send this message yourself");
});

test("every link is asked for under a key of its own", async () => {
  await open();
  await press(await screen.findByRole("button", { name: "Make the link" }));
  await press(button("Make another link"));
  const keys = make.mock.calls.map(([, key]) => key);
  expect(new Set(keys).size).toBe(2);
});

test("after an answer that never came the next press makes another one", async () => {
  make.mockRejectedValueOnce(lost());
  await open();
  await press(await screen.findByRole("button", { name: "Make the link" }));
  expect(screen.queryByText(new RegExp(TOKEN))).toBeNull();
  await press(button("Make the link"));
  expect(screen.getByText(new RegExp(TOKEN))).toBeTruthy();
  const keys = make.mock.calls.map(([, key]) => key);
  expect(new Set(keys).size).toBe(2);
});

test("too many links are refused in words", async () => {
  make.mockRejectedValueOnce(refused(429, "too_many_tries"));
  await open();
  await press(await screen.findByRole("button", { name: "Make the link" }));
  expect(screen.getByText("You made many links for this parcel")).toBeTruthy();
});

test("the phone's own share sheet gets the message and nothing else", async () => {
  const share = vi.fn(async () => undefined);
  vi.stubGlobal("navigator", Object.assign(Object.create(navigator) as Navigator, { share }));
  await open();
  await press(await screen.findByRole("button", { name: "Make the link" }));
  await press(button("Share"));
  expect(share).toHaveBeenCalledWith({
    text: `You can follow your parcel here: ${window.location.origin}/my-parcel/open/${TOKEN}`,
  });
});

test("a parcel that ended needs none, and without a network none is made", async () => {
  await open({ status: "DELIVERED" });
  expect(await screen.findByText("This parcel needs no link any more")).toBeTruthy();
  cleanup();
  await open({}, false);
  const maker = await screen.findByRole<HTMLButtonElement>("button", { name: "Make the link" });
  expect(maker.disabled).toBe(true);
});

test("in Swahili the message is in Swahili", async () => {
  await open({}, true, "sw");
  await press(await screen.findByRole("button", { name: "Tengeneza kiungo" }));
  expect(screen.getByText(/^Unaweza kufuatilia kifurushi chako hapa: http/)).toBeTruthy();
});
