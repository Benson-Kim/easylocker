// @vitest-environment happy-dom
import { act, cleanup, fireEvent, screen, waitFor } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import {
  button,
  field,
  lost,
  press,
  refused,
  setScreen,
  showPage,
  type,
} from "../../lib/testing/page";
import { CaseList } from "./CaseList";
import { Case } from "./CaseView";
import type { CaseDetails, CaseParcel, CasesPort } from "./port";
import { ReportProblem } from "./ReportProblem";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const parcel: CaseParcel = {
  id: "p1",
  trackingNumber: "4821709355128",
  recipientName: "Joseph Barasa",
  destination: "Locker, Kakamega",
  status: "IN_LOCKER",
};
const details = (more: Partial<CaseDetails> = {}): CaseDetails => ({
  id: "c1",
  reference: "7K4M2QXR",
  kind: "WRONG_OR_EMPTY",
  status: "IN_PROGRESS",
  parcel,
  changedAt: Date.now(),
  asOf: Date.now(),
  version: 2,
  openedAt: Date.now(),
  canAdd: true,
  entries: [
    {
      id: "e1",
      at: Date.now(),
      person: null,
      organisation: null,
      isOurs: false,
      message: "<b>We are looking</b>",
      photoNames: [],
    },
  ],
  ...more,
});
const list = (more: object = {}) => ({
  asOf: Date.now(),
  cases: [details()],
  nextCursor: null,
  ...more,
});
const port = {
  list: vi.fn<CasesPort["list"]>(),
  read: vi.fn<CasesPort["read"]>(),
  parcels: vi.fn<CasesPort["parcels"]>(),
  report: vi.fn<CasesPort["report"]>(),
  add: vi.fn<CasesPort["add"]>(),
};
const openList = (online = true) =>
  showPage(createElement(CaseList, { port, online, reportHref: "/cases/new" }));
const openReport = (given: CaseParcel | null = parcel, online = true) =>
  showPage(createElement(ReportProblem, { port, online, parcel: given }));
const openCase = (online = true) => showPage(createElement(Case, { port, caseId: "c1", online }));

beforeEach(() => {
  vi.resetAllMocks();
  port.list.mockResolvedValue(list());
  port.read.mockResolvedValue(details());
  port.parcels.mockResolvedValue([parcel]);
  port.report.mockResolvedValue(details({ status: "OPEN" }));
  port.add.mockResolvedValue({});
  setScreen("phone");
});
afterEach(cleanup);

describe("the list", () => {
  test.each(["phone", "wide"] as const)("a %s shows each case with its reference", async (size) => {
    setScreen(size);
    openList();
    expect(await screen.findByText("Wrong or empty")).toBeTruthy();
    expect(screen.getByText(/7K4M.2QXR/)).toBeTruthy();
    expect(screen.getByText("Being checked")).toBeTruthy();
    expect(screen.getByRole("link", { name: /7K4M/ }).getAttribute("href")).toBe("/cases/c1");
  });

  test("loading, empty, failed, forbidden and old are told apart", async () => {
    port.list.mockReturnValue(new Promise(() => undefined));
    openList();
    expect(screen.getByRole("status").textContent).toContain("Loading your problems");
    for (const [answer, words] of [
      [() => Promise.resolve(list({ cases: [] })), "No problems reported"],
      [
        () => Promise.reject(refused(500, "internal_error", { reference: "E7K4MQ29" })),
        /E7K4.MQ29/,
      ],
      [() => Promise.reject(refused(403, "missing_permission")), "You cannot see this"],
      [() => Promise.reject(lost()), "We could not reach our system"],
      [() => Promise.resolve(list({ asOf: Date.now() - 7_200_000 })), /This is 2 hours old/],
    ] as const) {
      cleanup();
      port.list.mockImplementation(answer);
      openList();
      await waitFor(() => expect(screen.getAllByText(words).length).toBeGreaterThan(0));
    }
  });

  test("without a network the last list stays", async () => {
    openList(false);
    await screen.findByText("Wrong or empty");
    expect(screen.getByText("This is the list as we last saw it.")).toBeTruthy();
  });
});

async function describeProblem() {
  await press(screen.getByRole("radio", { name: /^Damaged/ }));
  await press(button("Next: tell us more"));
  type("What happened?", "It was wet");
}

describe("reporting", () => {
  test("from a parcel it asks what is wrong, and then for words", async () => {
    openReport();
    await press(button("Next: tell us more"));
    expect(screen.getByText("Choose what went wrong.")).toBeTruthy();
    await press(screen.getByRole("radio", { name: /^Damaged/ }));
    await press(button("Next: tell us more"));
    await press(button("Send the report"));
    expect(screen.getByText(/Tell us what happened, even in a few words/)).toBeTruthy();
    expect(port.report).not.toHaveBeenCalled();
    type("What happened?", " It was wet ");
    await press(button("Send the report"));
    expect(port.report).toHaveBeenCalledWith(
      { parcelId: "p1", kind: "DAMAGED", message: "It was wet", photos: [] },
      expect.any(String),
    );
    const title = await screen.findByRole("heading", { name: "We have your report" });
    expect(document.activeElement).toBe(title);
    expect(screen.getByText(/7K4M.2QXR/)).toBeTruthy();
  });

  test("without a parcel it lets the person find one", async () => {
    openReport(null);
    expect(screen.getByText("Step 1 of 3")).toBeTruthy();
    await screen.findByRole("radio", { name: /Joseph Barasa/ });
    type("Find the parcel", "Joseph");
    await press(button("Find"));
    expect(port.parcels.mock.calls.at(-1)?.[0]).toBe("Joseph");
    await press(await screen.findByRole("radio", { name: /Joseph Barasa/ }));
    await press(button("Next: the problem"));
    expect(screen.getByText("Step 2 of 3")).toBeTruthy();
  });

  test("without an answer it asks again with the same key, and another photo is another report", async () => {
    port.report.mockRejectedValue(lost());
    openReport();
    await describeProblem();
    await press(button("Send the report"));
    expect(await screen.findByText("We do not know if this was saved")).toBeTruthy();
    await press(button("Check again"));
    const [first, second] = port.report.mock.calls;
    expect(second).toEqual(first);
    const input = document.querySelector('input[aria-label="Photos: Choose a file"]');
    const file = new File(["x"], "bag.png", { type: "image/png" });
    await act(async () => void fireEvent.change(input as Element, { target: { files: [file] } }));
    expect(await screen.findByRole("button", { name: "Remove bag.png" })).toBeTruthy();
    await press(button("Check again"));
    expect(port.report.mock.calls[2]?.[1]).not.toBe(first?.[1]);
  });

  test("without a network it is not sent, and says so", async () => {
    openReport(parcel, false);
    await describeProblem();
    expect(button("Send the report")).toHaveProperty("disabled", true);
    expect(screen.getByText(/Sending needs a network/)).toBeTruthy();
  });
});

describe("one case", () => {
  test("shows what was said as words, never as markup", async () => {
    openCase();
    expect(await screen.findByText("<b>We are looking</b>")).toBeTruthy();
    expect(screen.getByText("Support")).toBeTruthy();
  });

  test("an answer carries the version that was read, and is retried with its key", async () => {
    port.add.mockRejectedValueOnce(lost());
    openCase();
    await press(await screen.findByRole("button", { name: "Send" }));
    expect(screen.getByText("Write something, or add a photo.")).toBeTruthy();
    type("Your message", "Any news?");
    await press(button("Send"));
    await press(await screen.findByRole("button", { name: "Check again" }));
    expect(port.add.mock.calls[0]?.[0]).toMatchObject({ caseId: "c1", version: 2 });
    expect(port.add.mock.calls[1]).toEqual(port.add.mock.calls[0]);
    await waitFor(() => expect(field("Your message").value).toBe(""));
    expect(screen.getByText("Your message is added.").getAttribute("role")).toBe("status");
  });

  test("a newer entry is shown before mine is sent, and mine is kept", async () => {
    port.add.mockRejectedValueOnce(refused(409, "stale_version"));
    openCase();
    await screen.findByRole("button", { name: "Send" });
    type("Your message", "Any news?");
    port.read.mockResolvedValue(details({ version: 3 }));
    await press(button("Send"));
    expect(await screen.findByText("Someone else added to this case")).toBeTruthy();
    expect(field("Your message").value).toBe("Any news?");
    expect(port.add).toHaveBeenCalledTimes(1);
    await press(await screen.findByRole("button", { name: "Send my message anyway" }));
    expect(port.add.mock.calls[1]?.[0]).toMatchObject({ version: 3, message: "Any news?" });
    expect(port.add.mock.calls[1]?.[1]).not.toBe(port.add.mock.calls[0]?.[1]);
  });

  test("nothing can be added to a finished one", async () => {
    port.read.mockResolvedValue(details({ status: "RESOLVED" }));
    openCase();
    expect(await screen.findByText("This case is resolved")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Send" })).toBeNull();
  });

  test("one that is missing is told apart from an error", async () => {
    port.read.mockRejectedValue(refused(404, "not_found"));
    openCase();
    expect(await screen.findByText("We could not find this problem")).toBeTruthy();
  });
});
