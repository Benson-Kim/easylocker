// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { button, press, refused, setScreen, type } from "../../lib/testing/page";
import { COLLEAGUE, staffElement, type StaffTesting } from "../../lib/testing/staff";
import type { SellerDetails, SellersPort } from "./port";
import { SellerPage } from "./SellerPage";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/sellers/s",
}));

const seller: SellerDetails = {
  ...{ id: "s", version: 3, name: "<b>Savanna</b>", shortName: "SLR-1", isBusiness: true },
  ...{ status: "pending", registeredAt: Date.now() - 1_000, asOf: Date.now(), country: "KE" },
  ...{ phone: "+254700000733", email: null, address: null, taxNumber: "•••84K" },
  ...{ isTaxNumberChecked: false, decisions: [], limits: null },
  papers: [
    {
      ...{ id: "paper", version: 2, kind: "kyc", isPicture: true, sizeKb: 1, answer: "pending" },
      ...{ answeredBy: null, endsOn: null, sentAt: Date.now() },
    },
  ],
} as SellerDetails;
const port = {
  list: vi.fn<SellersPort["list"]>(),
  load: vi.fn<SellersPort["load"]>(),
  decide: vi.fn<SellersPort["decide"]>(),
  answerPaper: vi.fn<SellersPort["answerPaper"]>(),
};
const REASON = "What did you look at, and why this decision?";

async function open(shown: SellerDetails = seller, options: StaffTesting = {}) {
  port.load.mockResolvedValue(shown);
  const page = createElement(SellerPage, { port, sellerId: "s" });
  render(staffElement(page, { role: "operations", ...options }));
  await screen.findByText("Decisions so far");
}
const dialog = async () => within(await screen.findByRole("dialog"));

beforeEach(() => {
  setScreen("wide");
  vi.resetAllMocks();
});
afterEach(cleanup);

test("what a seller typed is shown as text, and their phone number only on request", async () => {
  await open();
  expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("<b>Savanna</b>");
  expect(document.body.textContent).not.toMatch(/0700|254700/);
});

test("approving needs a reason and sends the version that was read", async () => {
  await open();
  await press(button("Approve"));
  expect(screen.getByText("Write the reason first.")).toBeTruthy();
  type(REASON, "Saw the certificate.");
  await press(button("Approve"));
  const asked = await dialog();
  port.decide.mockResolvedValue(null);
  await press(asked.getByRole("button", { name: "Approve" }));
  expect(port.decide).toHaveBeenCalledExactlyOnceWith(
    { sellerId: "s", version: 3, decision: "approve", reason: "Saw the certificate." },
    expect.any(String),
  );
});

test("a tax number that another seller holds is told to staff, and nothing is done", async () => {
  await open();
  type(REASON, "Saw the certificate.");
  await press(button("Approve"));
  const asked = await dialog();
  port.decide.mockRejectedValue(refused(409, "tax_number_in_use"));
  await press(asked.getByRole("button", { name: "Approve" }));
  expect(asked.getByText("Another active seller has this tax number")).toBeTruthy();
  expect(asked.getByText(/Do not tell either of them about the other/)).toBeTruthy();
});

test("a paper nobody has seen cannot be accepted", async () => {
  await open();
  await press(screen.getByRole("button", { name: "Accept: Identity or registration" }));
  const asked = await dialog();
  await press(asked.getByRole("button", { name: "Accept" }));
  expect(asked.getByText("Say that you have seen it, or leave it.")).toBeTruthy();
  expect(port.answerPaper).not.toHaveBeenCalled();
  fireEvent.click(asked.getByRole("checkbox"));
  port.answerPaper.mockResolvedValue(null);
  await press(asked.getByRole("button", { name: "Accept" }));
  expect(port.answerPaper).toHaveBeenCalledWith(
    { sellerId: "s", paperId: "paper", version: 2, isGood: true },
    expect.any(String),
  );
});

test("each standing offers only what the server allows from there, and only to who may", async () => {
  const offered = () =>
    ["Approve", "Do not approve", "Suspend", "Let them back in"].filter(
      (name) => screen.queryByRole("button", { name }) !== null,
    );
  await open();
  expect(offered()).toEqual(["Approve", "Do not approve"]);
  cleanup();
  await open({ ...seller, status: "active" });
  expect(offered()).toEqual(["Suspend"]);
  cleanup();
  await open({ ...seller, status: "suspended" });
  expect(offered()).toEqual(["Let them back in"]);
  cleanup();
  await open({ ...seller, status: "closed" });
  expect(offered()).toEqual([]);
  cleanup();
  await open({ ...seller, status: "active" }, { without: ["organisations.suspend"] });
  expect(offered()).toEqual([]);
});

test("whoever registered a seller is told so, and is not asked to approve again", async () => {
  await open();
  type(REASON, "Saw the certificate.");
  await press(button("Approve"));
  const asked = await dialog();
  port.decide.mockRejectedValue(refused(403, "registered_by_you"));
  await press(asked.getByRole("button", { name: "Approve" }));
  expect(asked.getByText("A colleague has to decide this")).toBeTruthy();
  await press(asked.getByRole("button", { name: "Close" }));
  await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  expect(screen.queryByRole("button", { name: "Approve" })).toBeNull();
  expect(screen.getByRole("button", { name: "Do not approve" })).toBeTruthy();
  expect(screen.getByText(/^You registered this seller/)).toBeTruthy();
});

test("two people deciding at once: the slower one sees what the first decided", async () => {
  await open();
  type(REASON, "Saw the certificate.");
  await press(button("Approve"));
  const asked = await dialog();
  port.decide.mockRejectedValue(refused(409, "not_possible_in_this_state"));
  port.load.mockResolvedValue({
    ...seller,
    version: 4,
    status: "closed",
    decisions: [{ decision: "rejected", reason: "A false paper.", by: COLLEAGUE, at: Date.now() }],
  });
  await press(asked.getByRole("button", { name: "Approve" }));
  expect(await screen.findByText("This was decided already")).toBeTruthy();
  expect(await screen.findByText("A false paper.")).toBeTruthy();
});
