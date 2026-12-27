// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { noteProblem } from "../../components/staff/note";
import type { ApiClient } from "../../lib/api/client";
import { button, lost, press, refused, setScreen, type } from "../../lib/testing/page";
import {
  COLLEAGUE,
  ME,
  onRightsLost,
  staffElement,
  type StaffTesting,
} from "../../lib/testing/staff";
import { problemsAdapter } from "./adapter";
import { inOrder, problemFilterFrom, problemsHref } from "./model";
import type { Problem, ProblemDetails, ProblemsPort } from "./port";
import { ProblemPage } from "./ProblemPage";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/problems/p",
}));

const problem: ProblemDetails = {
  id: "p",
  version: 4,
  kind: "bad_grant",
  status: "in_review",
  parcelId: "parcel",
  deviceId: "device-1",
  missing: null,
  reviewerId: ME,
  raisedAt: Date.now() - 3_600_000,
  settled: null,
  asOf: Date.now(),
  records: [],
  parcel: null,
  device: null,
  placeNames: {},
};
const gap: ProblemDetails = {
  ...problem,
  kind: "sequence_gap",
  missing: { first: 212, last: 214 },
  device: {
    id: "device-1",
    status: "active",
    userId: null,
    lastHeardAt: null,
    completeThrough: 211,
    lastNumber: 223,
  },
};

const calls = {
  settle: vi.fn<ProblemsPort["settle"]>(),
  load: vi.fn<ProblemsPort["load"]>(),
  take: vi.fn<ProblemsPort["take"]>(),
  passUp: vi.fn<ProblemsPort["passUp"]>(),
  closeGap: vi.fn<ProblemsPort["closeGap"]>(),
  list: vi.fn<ProblemsPort["list"]>(),
};

async function open(shown: ProblemDetails = problem, options: StaffTesting = {}) {
  calls.load.mockResolvedValue(shown);
  render(staffElement(createElement(ProblemPage, { port: calls, problemId: "p" }), options));
  await screen.findByRole("heading", { level: 1 });
  await screen.findByText("The device");
}

const REASON = "The recipient described the parcel.";
async function askToAccept() {
  fireEvent.click(screen.getByRole("radio", { name: /This record is right/ }));
  type("What made you sure?", REASON);
  await press(button("See what will happen"));
  return within(await screen.findByRole("dialog"));
}

beforeEach(() => {
  setScreen("wide");
  vi.resetAllMocks();
});
afterEach(cleanup);

describe("deciding", () => {
  test("says what will happen, starts on the safe choice and sends the version that was read", async () => {
    await open();
    calls.settle.mockResolvedValue(null);
    const dialog = await askToAccept();
    expect(dialog.getByText(/^This is final/)).toBeTruthy();
    expect(dialog.getByText(/^Every record stays/)).toBeTruthy();
    await waitFor(() => expect(document.activeElement?.textContent).toBe("Do not decide yet"));
    expect(calls.settle).not.toHaveBeenCalled();
    await press(dialog.getByRole("button", { name: "Let it count" }));
    expect(calls.settle).toHaveBeenCalledExactlyOnceWith(
      { id: "p", version: 4, ruling: "accepted", reason: REASON },
      expect.any(String),
    );
    expect(await screen.findByText("Decided")).toBeTruthy();
  });

  test("a lost answer is neither done nor undone, and is looked up before anything is sent again", async () => {
    await open();
    calls.settle.mockRejectedValue(lost());
    const dialog = await askToAccept();
    await press(dialog.getByRole("button", { name: "Let it count" }));
    expect(dialog.getByText("We do not know yet if this happened")).toBeTruthy();
    expect(dialog.queryByRole("button", { name: "Let it count" })).toBeNull();
    expect(screen.queryByText("Decided")).toBeNull();
    calls.load.mockResolvedValue({ ...problem, asOf: problem.asOf + 1 });
    await press(dialog.getByRole("button", { name: "See what happened" }));
    expect(await screen.findByText("It has not happened so far")).toBeTruthy();
    expect(calls.settle).toHaveBeenCalledTimes(1);

    await press(button("See what will happen"));
    const again = within(await screen.findByRole("dialog"));
    await press(again.getByRole("button", { name: "Let it count" }));
    const keys = calls.settle.mock.calls.map(([, key]) => key);
    expect(keys).toHaveLength(2);
    expect(keys[0]).toBe(keys[1]);
  });

  test("after a lost answer a record that moved on is shown as it is, not as this person’s doing", async () => {
    await open();
    calls.settle.mockRejectedValue(lost());
    const dialog = await askToAccept();
    await press(dialog.getByRole("button", { name: "Let it count" }));
    calls.load.mockResolvedValue({
      ...problem,
      version: 5,
      status: "resolved",
      settled: { ruling: "rejected", reason: "Not theirs.", by: COLLEAGUE, at: Date.now() },
    });
    await press(dialog.getByRole("button", { name: "See what happened" }));
    expect(await screen.findByText("The record changed after you asked")).toBeTruthy();
    expect(screen.getByText("The record was turned down.")).toBeTruthy();
    expect(screen.getByText("A colleague")).toBeTruthy();
    expect(screen.queryByText("Decided")).toBeNull();
  });

  test("a colleague who was faster closes the question, and what was typed stays", async () => {
    await open();
    calls.settle.mockRejectedValue(refused(409, "stale_version"));
    const dialog = await askToAccept();
    calls.load.mockResolvedValue({ ...problem, version: 5, status: "escalated" });
    await press(dialog.getByRole("button", { name: "Let it count" }));
    expect(await screen.findByText("This changed while you were reading")).toBeTruthy();
    expect(await screen.findByText("This was passed up")).toBeTruthy();
    expect(screen.getByLabelText<HTMLTextAreaElement>("What made you sure?").value).toBe(REASON);
  });

  test("rights that were taken away are asked for again, and nothing is said to be done", async () => {
    await open();
    calls.settle.mockRejectedValue(refused(403, "missing_permission"));
    const dialog = await askToAccept();
    await press(dialog.getByRole("button", { name: "Let it count" }));
    expect(dialog.getByText("You may no longer do this")).toBeTruthy();
    expect(onRightsLost).toHaveBeenCalledTimes(1);
  });

  test("nothing goes on without a choice and a reason, nor with a phone number in it", async () => {
    await open();
    await press(button("See what will happen"));
    expect(screen.getByText("Choose one first.")).toBeTruthy();
    expect(screen.getByText("Write the reason first.")).toBeTruthy();
    fireEvent.click(screen.getByRole("radio", { name: /This record is wrong/ }));
    type("What made you sure?", "Called 0700 000 412");
    await press(button("See what will happen"));
    expect(screen.getByText(/^There is a long number in this/)).toBeTruthy();
    expect(screen.queryByRole("dialog")).toBeNull();
  });
});

describe("who may decide", () => {
  test("someone without the permission reads the evidence and is offered no step", async () => {
    await open(problem, { role: "operations" });
    expect(screen.getByText("You can read this. Support decides.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: /Decide|Pass it up|See what/ })).toBeNull();
  });

  test("the owner of the device cannot decide about it", async () => {
    await open({ ...problem, device: gap.device && { ...gap.device, userId: ME } });
    expect(screen.getByText("This device is yours, so a colleague has to decide.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "See what will happen" })).toBeNull();
  });

  test("a problem has to be taken before it is decided", async () => {
    await open({ ...problem, status: "open", reviewerId: null });
    expect(screen.queryByRole("button", { name: "See what will happen" })).toBeNull();
    await press(button("Take it"));
    const dialog = within(await screen.findByRole("dialog"));
    calls.take.mockResolvedValue(null);
    await press(dialog.getByRole("button", { name: "Take it" }));
    expect(calls.take).toHaveBeenCalledWith({ id: "p", version: 4 }, expect.any(String));
  });
});

describe("missing numbers", () => {
  test("closing names the numbers and sends exactly those that were read", async () => {
    await open(gap);
    calls.closeGap.mockResolvedValue(null);
    expect(screen.getByText("At most 9")).toBeTruthy();
    type("Why will they never come?", "The phone burned.");
    await press(button("See what will happen"));
    const dialog = within(await screen.findByRole("dialog"));
    expect(dialog.getByText(/^Records 212 to 214 are treated as lost/)).toBeTruthy();
    await press(dialog.getByRole("button", { name: "Close the gap" }));
    expect(calls.closeGap).toHaveBeenCalledWith(
      { deviceId: "device-1", first: 212, last: 214, reason: "The phone burned." },
      expect.any(String),
    );
  });

  test("once they have arrived there is nothing to close", async () => {
    await open({ ...gap, device: gap.device && { ...gap.device, completeThrough: 223 } });
    expect(screen.getByText("The missing records have arrived")).toBeTruthy();
    expect(screen.queryByLabelText("Why will they never come?")).toBeNull();
  });
});

describe("the list", () => {
  const row = (id: string, raisedAt: number): Problem => ({ ...problem, id, raisedAt });

  test("puts the longest waiting first only when the whole list is here", () => {
    const rows = [row("new", 3), row("old", 1), row("middle", 2)];
    expect(inOrder(rows, true).map(({ id }) => id)).toEqual(["old", "middle", "new"]);
    expect(inOrder(rows, false)).toBe(rows);
  });

  test("its filter lives in the address, and nonsense there means the usual list", () => {
    const filter = { status: "escalated", kind: "bad_grant" } as const;
    const query = Object.fromEntries(
      new URL(problemsHref(filter), "https://x.example").searchParams,
    );
    expect(problemFilterFrom(query)).toEqual(filter);
    expect(problemFilterFrom({ show: ["open"], kind: "constructor" })).toEqual({
      status: "open",
      kind: null,
    });
    expect(problemsHref({ status: "open", kind: null })).toBe("/problems");
  });
});

describe("reading from the server", () => {
  const event = {
    id: "e",
    device_id: "d",
    sequence: 3,
    kind: "TRANSFER",
    state: "conflict",
    reason: null,
    flags: [],
    occurred_at: null,
    received_at: "2026-12-24T06:10:00Z",
    facts: { from_holder: "x", to_holder: null, distance_to_place_m: "12", evidence_refs: 4 },
  };
  const stored = {
    ...{ id: "p", version: 1, kind: "bad_grant", status: "open", parcel_id: "parcel" },
    ...{ device_id: "d", first_missing: null, last_missing: null, detail: null },
    ...{ reviewer_id: null, ruling: null, resolution: null, resolved_by: null },
    ...{ resolved_at: null, created_at: "2026-12-24T06:10:00Z", as_of: "2026-12-24T07:00:00Z" },
    events: [event],
  };
  const read = vi.fn((path: string) =>
    path.startsWith("/custody-exceptions") ? Promise.resolve(stored) : Promise.reject(lost()),
  );
  const parcel = vi.fn(() => Promise.reject(refused(404, "not_found")));
  const api = { read, write: vi.fn(), parcel } as unknown as ApiClient;
  const signal = () => new AbortController().signal;

  test("facts of any shape and records that cannot be read beside it do not break the page", async () => {
    read.mockClear();
    const all = { seesParcels: true, seesDevices: true, seesPlaces: true };
    const found = await problemsAdapter(api, all).load("p", signal());
    expect(found).toMatchObject({ parcel: null, device: null, placeNames: {} });
    expect(found.records[0]).toMatchObject({ movement: null, number: 3 });
  });

  test("asks for nothing this person may not see", async () => {
    read.mockClear();
    parcel.mockClear();
    const none = { seesParcels: false, seesDevices: false, seesPlaces: false };
    await problemsAdapter(api, none).load("p", signal());
    expect(parcel).not.toHaveBeenCalled();
    expect(read.mock.calls.map(([path]) => path)).toEqual(["/custody-exceptions/p"]);
  });
});

test.each([
  ["", "missing"],
  ["ok", "short"],
  ["My code is 482 913", "secret"],
  ["Call +254 700 000 412", "secret"],
  ["ID 12345678", "secret"],
  ["They waited 20 minutes on 24 December", null],
])("the reason %j is %s", (text, wanted) => {
  expect(noteProblem(text)).toBe(wanted);
});
