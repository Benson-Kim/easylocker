// @vitest-environment happy-dom
import "../../lib/i18n/holders";
import "../../lib/i18n/people";

import { cleanup, render, screen, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { button, press, refused, setScreen } from "../../lib/testing/page";
import { COLLEAGUE, ME, staffElement, type StaffTesting } from "../../lib/testing/staff";
import { story } from "../demo/staff/story";
import { approvalsAdapter } from "./adapter";
import { ApprovalPage } from "./ApprovalPage";
import type { ApprovalsPort, CorrectionFacts, RequestDetails } from "./port";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

const NOW = Date.now();
const named = (id: string, name: string) => ({ id, name, detail: null, phoneEnd: null });
const correction: CorrectionFacts = {
  ...{ id: "c", version: 1, happenedAt: NOW - 3_600_000, evidence: "Mary read it to me" },
  from: { kind: "LOCATION", id: "nakuru" },
  to: { kind: "LOCATION", id: "park" },
  names: { nakuru: named("nakuru", "Nakuru"), park: named("park", "Bus Park") },
  ...{ hasAskedBuyer: false, isMade: false, askedLately: 6, takerHasNoPhone: false },
};
const request: RequestDetails = {
  ...{ id: "r", version: 1, about: "correct_holder", subjectId: "c", subjectName: null },
  ...{ reason: "Mary read it to me", status: "open", role: null, askedBy: COLLEAGUE },
  ...{ askedByName: null, answeredByName: null, askedAt: NOW, endsAt: NOW + 3_600_000 },
  ...{ answeredBy: null, answeredAt: null, usedAt: null, stillApplies: true, missing: [] },
  asOf: NOW,
  evidence: { kind: "correction", correction, story, wait: null },
};
const port = {
  list: vi.fn<ApprovalsPort["list"]>(),
  load: vi.fn<ApprovalsPort["load"]>(),
  approve: vi.fn<ApprovalsPort["approve"]>(),
  decline: vi.fn<ApprovalsPort["decline"]>(),
  correct: vi.fn<ApprovalsPort["correct"]>(),
  contact: vi.fn<ApprovalsPort["contact"]>(),
};

async function open(
  about: Partial<CorrectionFacts> = {},
  more: Partial<RequestDetails> = {},
  options: StaffTesting = {},
) {
  const evidence = { kind: "correction", story, wait: null } as const;
  port.load.mockResolvedValue({
    ...request,
    evidence: { ...evidence, correction: { ...correction, ...about } },
    ...more,
  });
  const page = createElement(ApprovalPage, { port, group: "parcels", requestId: "r" });
  render(staffElement(page, options));
  await screen.findByText("1. Look at the evidence");
}
const approve = () => screen.queryByRole("button", { name: "Approve" });

beforeEach(() => {
  setScreen("wide");
  vi.resetAllMocks();
});
afterEach(cleanup);

describe("a second person looks at a correction", () => {
  test("sees both holders, who is let off, and how often this colleague asked", async () => {
    await open();
    expect(screen.getAllByText("Bus Park").length).toBeGreaterThan(0);
    expect(screen.getByText(/After this, Nakuru does not answer for the parcel/)).toBeTruthy();
    expect(screen.getByText(/asked for 6 corrections in the last 30 days/)).toBeTruthy();
  });

  test("is told when it goes against the last hand-over, or to a rider without a phone", async () => {
    await open();
    expect(screen.queryByText("This is from before the last hand-over on record")).toBeNull();
    cleanup();
    await open({ happenedAt: 1, takerHasNoPhone: true, to: { kind: "RIDER", id: "r" } });
    expect(screen.getByText("This is from before the last hand-over on record")).toBeTruthy();
    expect(screen.getByText("We know of no working phone of this rider")).toBeTruthy();
  });

  test("agreeing puts exactly the correction that was read on the record", async () => {
    await open();
    await press(button("Approve"));
    const dialog = within(await screen.findByRole("dialog"));
    expect(dialog.getByText(/^The record changes at once\. Bus Park answers/)).toBeTruthy();
    port.approve.mockResolvedValue(null);
    await press(dialog.getByRole("button", { name: "Approve" }));
    expect(port.approve.mock.calls[0]?.[1]).toEqual({
      ...{ id: "r", version: 1, correction: { id: "c", version: 1 } },
    });
  });

  test("a delivery by word says that nobody can undo it", async () => {
    await open({ to: { kind: "RECIPIENT", id: "p" }, hasAskedBuyer: true });
    await press(button("Approve"));
    const dialog = within(await screen.findByRole("dialog"));
    expect(dialog.getByText(/^The parcel counts as delivered/)).toBeTruthy();
  });

  test.each(["from", "to"] as const)("whoever is the side %s cannot answer", async (side) => {
    await open({ [side]: { kind: "RIDER", id: ME } });
    expect(approve()).toBeNull();
    expect(screen.getByText(/^You are one of the two sides here/)).toBeTruthy();
  });

  test("a parcel that could not be read is not agreed to unseen", async () => {
    await open({}, { evidence: { kind: "correction", correction, story: null, wait: null } });
    expect(approve()).toBeNull();
  });

  test("what two agreed to and nobody finished can be finished once", async () => {
    await open({}, { status: "approved", version: 2, answeredBy: ME, answeredAt: NOW });
    await press(button("Put it on the record now"));
    const dialog = within(await screen.findByRole("dialog"));
    port.correct.mockResolvedValue(null);
    await press(dialog.getByRole("button", { name: "Put it on the record now" }));
    expect(port.correct.mock.calls[0]?.slice(0, 2)).toEqual(["r", { id: "c", version: 1 }]);
    cleanup();
    await open({ isMade: true }, { status: "used", version: 3, usedAt: NOW });
    expect(screen.queryByRole("button", { name: "Put it on the record now" })).toBeNull();
  });
});

describe("agreeing and correcting are two calls", () => {
  const signal = new AbortController().signal;
  const adapterWith = (write: () => Promise<unknown>) => {
    const api = { read: vi.fn(), write } as unknown as ApiClient;
    const reader = { seesCodes: false, seesProblems: false };
    const load = () => Promise.reject(refused(500, "unexpected"));
    return approvalsAdapter(api, reader, { load }, { seesStaff: false, organisationId: "o" });
  };
  const answer = { id: "r", version: 1, correction: { id: "c", version: 1 } };

  test("each with a key of its own, so that repeating does neither twice", async () => {
    const write = vi.fn(() => Promise.resolve({}));
    await adapterWith(write).approve("parcels", answer, "k");
    const sent = write.mock.calls as unknown as [string, string, string, object][];
    expect(sent.map(([, path, key]) => [path, key])).toEqual([
      ["/approvals/r/approve", "k"],
      ["/custody-corrections/c/apply", "k-correct"],
    ]);
    expect(sent[1]?.[3]).toEqual({ version: 1, approval_id: "r" });
  });

  test.each([
    ["movement_refused", "correction_refused"],
    ["holder_moved_on", "correction_moved"],
    ["own_parcel", "own_parcel"],
  ])("%s after agreeing is told as %s", async (code, told) => {
    const write = vi
      .fn<() => Promise<unknown>>()
      .mockResolvedValueOnce({})
      .mockRejectedValueOnce(refused(409, code));
    await expect(adapterWith(write).approve("parcels", answer, "k")).rejects.toMatchObject({
      problem: { code: told },
    });
  });

  test("a parcel kept back by the reading limit is told as such", async () => {
    const wait = refused(429, "too_many_parcels", { retryAt: NOW + 60_000 });
    const item = {
      ...{ id: "r", version: 1, kind: "correct_holder", subject_id: "c", reason: "Seen" },
      ...{ status: "open", requested_by: COLLEAGUE, decided_by: null, decided_at: null },
      ...{ used_at: null, created_at: "2026-12-24T06:00:00Z", expires_at: "2026-12-27T06:00:00Z" },
      as_of: "2026-12-24T07:00:00Z",
    };
    const word = {
      ...{ id: "c", version: 1, parcel_id: "p", from_kind: "SELLER", from_id: "s" },
      ...{ to_kind: "LOCATION", to_id: "l", happened_at: item.created_at, evidence: "Seen" },
      ...{ recipient_agrees: false, applied_at: null, holders: [], as_of: item.as_of },
    };
    const answers: Record<string, unknown> = {
      "/approvals/r": item,
      "/custody-corrections/c": word,
      "/approvals": { items: [item], next_cursor: null },
    };
    const read = (path: string) => Promise.resolve(answers[path]);
    const api = { read, write: vi.fn(), parcel: () => Promise.reject(wait) };
    const found = await approvalsAdapter(
      api as unknown as ApiClient,
      { seesCodes: false, seesProblems: false },
      { load: () => Promise.reject(wait) },
      { seesStaff: false, organisationId: "o" },
    ).load("parcels", "r", signal);
    expect(found.evidence).toMatchObject({ kind: "correction", story: null });
    expect(found.evidence.kind === "correction" && found.evidence.wait).toBeTruthy();
    expect(found.evidence).toMatchObject({ correction: { askedLately: 1 } });
  });
});
