// @vitest-environment happy-dom
import { cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import "../../lib/i18n/people";
import type { ApiClient } from "../../lib/api/client";
import { button, lost, press, refused, setScreen } from "../../lib/testing/page";
import { COLLEAGUE, ME, staffElement, type StaffTesting } from "../../lib/testing/staff";
import { samplePermissions } from "../demo/samplePermissions";
import { story } from "../demo/staff/story";
import { approvalsAdapter, parcelNumbersIn } from "./adapter";
import type { ProblemDetails } from "../problems/port";
import { ApprovalPage } from "./ApprovalPage";
import { groupsFor, inOrder, requestFilterFrom, requestsHref, whyNotApprove } from "./model";
import type { ApprovalsPort, Request, RequestDetails, RequestGroup, SettingFacts } from "./port";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/approvals/r",
}));

const NOW = Date.now();
const UNNAMED = { seesStaff: false, organisationId: "o" };
const request: RequestDetails = {
  id: "r",
  version: 1,
  about: "extra_code",
  subjectId: "code",
  subjectName: null,
  reason: "Parcel 6923 2321 24075. Mixed up two messages.",
  status: "open",
  ...{ role: null, askedByName: null, answeredByName: null },
  askedBy: COLLEAGUE,
  askedAt: NOW - 60_000,
  endsAt: NOW + 3_600_000,
  answeredBy: null,
  answeredAt: null,
  usedAt: null,
  stillApplies: true,
  missing: [],
  asOf: NOW,
  evidence: { kind: "parcel", story },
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
  shown: RequestDetails = request,
  options: StaffTesting & { group?: RequestGroup } = {},
) {
  const { group = "parcels", ...staff } = options;
  port.load.mockResolvedValue(shown);
  const page = createElement(ApprovalPage, { port, group, requestId: "r" });
  render(staffElement(page, { role: "operations", ...staff }));
  await screen.findByText("1. Look at the evidence");
}
const approveButton = () => screen.queryByRole("button", { name: "Approve" });

beforeEach(() => {
  setScreen("wide");
  vi.resetAllMocks();
});
afterEach(cleanup);

describe("answering a request", () => {
  test("shows the evidence before the asker’s words, and the two answers look alike", async () => {
    await open();
    const headings = screen.getAllByRole("heading").map((one) => one.textContent);
    const at = (text: string) => headings.findIndex((one) => one?.includes(text));
    expect(at("Look at the evidence")).toBeLessThan(at("Who has it now"));
    expect(at("Who has it now")).toBeLessThan(at("Why they ask"));
    expect(at("Why they ask")).toBeLessThan(at("Your answer"));
    const looks = [button("Approve"), button("Decline")].map(({ className }) => className);
    expect(looks[0]).toBe(looks[1]);
  });

  test("asks once more on the safe choice, then sends the version that was read", async () => {
    await open();
    port.approve.mockResolvedValue(null);
    await press(button("Approve"));
    const dialog = within(await screen.findByRole("dialog"));
    await waitFor(() =>
      expect(document.activeElement?.textContent).toBe("Go back to the evidence"),
    );
    await press(dialog.getByRole("button", { name: "Approve" }));
    expect(port.approve).toHaveBeenCalledExactlyOnceWith(
      "parcels",
      { id: "r", version: 1 },
      expect.any(String),
    );
  });

  test("a hand-over without a code is judged by its record, and used on the problem’s page", async () => {
    const problem: ProblemDetails = {
      ...({
        id: "problem",
        version: 2,
        kind: "bad_grant",
        status: "in_review",
        parcelId: "p",
      } as const),
      ...{
        deviceId: "d",
        personId: null,
        missing: null,
        objection: null,
        unlikeCorrection: null,
        answer: null,
        ourWord: null,
        notes: [],
        reviewerName: null,
        wrote: null,
        reviewerId: null,
        raisedAt: NOW,
        dueAt: null,
      },
      ...{ settled: null, asOf: NOW, records: [], second: null, parcel: null, device: null },
      placeNames: {},
    };
    const asked = { ...request, about: "accept_hand_over", subjectId: "problem" } as const;
    await open({ ...asked, evidence: { kind: "problem", problem, story } });
    expect(screen.getByText("Handed over with no valid code")).toBeTruthy();
    expect(approveButton()).toBeTruthy();
    cleanup();
    await open({
      ...asked,
      ...{ status: "approved", answeredBy: ME, answeredAt: NOW },
      evidence: { kind: "problem", problem, story },
    });
    expect(screen.getByRole("link", { name: "Decide the problem now" }).getAttribute("href")).toBe(
      "/problems/problem",
    );
  });

  test("a step that this page cannot show cannot be approved on it", async () => {
    await open({ ...request, about: "unknownStep", evidence: { kind: "notShown" } });
    expect(approveButton()).toBeNull();
    expect(screen.getAllByText(/^This page cannot show what this request is about/)).toBeTruthy();
    expect(button("Decline")).toBeTruthy();
  });

  test("whoever asked can only take it back", async () => {
    await open({ ...request, askedBy: ME });
    expect(screen.getByText(/^You asked for this, so someone else has to answer/)).toBeTruthy();
    expect(approveButton()).toBeNull();
    await press(button("Take it back"));
    const dialog = within(await screen.findByRole("dialog"));
    port.decline.mockResolvedValue(null);
    await press(dialog.getByRole("button", { name: "Take it back" }));
    expect(port.decline).toHaveBeenCalledTimes(1);
  });

  test("the same person under another account hears it from the server, and nothing is approved", async () => {
    await open();
    port.approve.mockRejectedValue(refused(403, "second_person_needed"));
    await press(button("Approve"));
    const dialog = within(await screen.findByRole("dialog"));
    await press(dialog.getByRole("button", { name: "Approve" }));
    expect(dialog.getByText("Someone else has to answer")).toBeTruthy();
    expect(dialog.getAllByRole("button").map((one) => one.textContent)).toEqual(["Close"]);
    expect(dialog.queryByRole("group", { name: "What will happen" })).toBeNull();
    await press(dialog.getByRole("button", { name: "Close" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(approveButton()).toBeNull();
    expect(screen.getByText(/^You asked for this, so someone else has to answer/)).toBeTruthy();
    expect(
      screen.queryByText("It is on the record with both names. Tell whoever asked."),
    ).toBeNull();
  });

  test("a request taken back while it was read closes the question and shows how it stands", async () => {
    await open();
    port.approve.mockRejectedValue(refused(409, "stale_version"));
    await press(button("Approve"));
    const dialog = within(await screen.findByRole("dialog"));
    port.load.mockResolvedValue({
      ...request,
      version: 2,
      status: "declined",
      answeredBy: COLLEAGUE,
      answeredAt: NOW,
    });
    await press(dialog.getByRole("button", { name: "Approve" }));
    expect(await screen.findByText("This changed while you were reading")).toBeTruthy();
    await waitFor(() => expect(screen.queryByText("3. Your answer")).toBeNull());
  });

  test("a lost answer offers to look, not to approve again", async () => {
    await open();
    port.approve.mockRejectedValue(lost());
    await press(button("Approve"));
    const dialog = within(await screen.findByRole("dialog"));
    await press(dialog.getByRole("button", { name: "Approve" }));
    expect(dialog.getAllByRole("button").map((one) => one.textContent)).toEqual([
      "See what happened",
      "Close",
    ]);
  });

  test("closing the question after a lost answer looks at the record as well", async () => {
    await open();
    port.approve.mockRejectedValue(lost());
    await press(button("Approve"));
    const dialog = within(await screen.findByRole("dialog"));
    await press(dialog.getByRole("button", { name: "Approve" }));
    const reads = port.load.mock.calls.length;
    await press(dialog.getByRole("button", { name: "Close" }));
    expect(port.load.mock.calls.length).toBe(reads + 1);
    expect(await screen.findByText("It has not happened so far")).toBeTruthy();
  });

  test.each([
    [refused(403, "missing_permission"), "You may no longer do this"],
    [refused(401, "sign_in_again"), "Show that it is you first"],
    [refused(429, "too_many", { retryAt: Date.now() + 60_000 }), "Too many steps in a short time"],
  ])("a refusal that would only come again takes the button away: %s", async (failure, title) => {
    await open();
    port.approve.mockRejectedValue(failure);
    await press(button("Approve"));
    const dialog = within(await screen.findByRole("dialog"));
    await press(dialog.getByRole("button", { name: "Approve" }));
    expect(dialog.getByText(title)).toBeTruthy();
    expect(dialog.queryByRole("button", { name: "Approve" })).toBeNull();
  });
});

describe("when nobody can say yes", () => {
  const why = (change: Partial<RequestDetails>, isMine = false, now = NOW) =>
    whyNotApprove({ ...request, ...change }, isMine, now);

  test.each([
    ["its time ran out while the page was open", why({}, false, NOW + 3_600_000), "over"],
    ["the place changed since", why({ stillApplies: false }), "changed"],
    ["it was answered", why({ status: "approved" }), "answered"],
    ["the code is another parcel’s", why({ evidence: { kind: "otherParcel" } }), "otherParcel"],
    ["no parcel is named", why({ evidence: { kind: "notNamed" } }), "notNamed"],
    ["the evidence could not be read", why({ evidence: { kind: "unread" } }), "unread"],
    ["they asked themselves", why({}, true), "own"],
    ["all is well", why({}), null],
  ])("because %s", (_, found, wanted) => {
    expect(found).toBe(wanted);
  });

  test("a request without evidence can be declined and not approved", async () => {
    await open({ ...request, evidence: { kind: "otherParcel" } });
    expect(approveButton()).toBeNull();
    expect(button("Decline")).toBeTruthy();
  });

  test("a record that came after the request is pointed out", async () => {
    await open({ ...request, askedAt: 0 });
    expect(screen.getByText("Something was recorded after this was asked")).toBeTruthy();
  });
});

describe("the parcel behind a code", () => {
  const stored = {
    ...{ id: "r", version: 1, kind: "extra_code", subject_id: "code-1", status: "open" },
    ...{ requested_by: COLLEAGUE, created_at: "2026-12-24T07:00:00Z" },
    ...{ expires_at: "2026-12-27T07:00:00Z", decided_by: null, decided_at: null, used_at: null },
    ...{ as_of: "2026-12-24T08:00:00Z", reason: "Parcel 6923 2321 24075. Mixed up." },
  };
  const parcelDto = {
    ...{ id: "parcel-1", version: 1, as_of: stored.as_of, created_at: stored.created_at },
    ...{ tracking_number: "6923232124075", status: "AT_POINT", service: "STANDARD" },
    recipient: { name: "A", phone: "+254700000412", email: null },
    destination: { kind: "POINT", name: "Nakuru", address: null, location: null },
    size: { length_mm: 1, width_mm: 1, height_mm: 1, weight_g: 1 },
    price: { currency: "KES", total: "250.00", lines: [] },
    ...{ pay_on_delivery: "0.00", declared_value: null, handoffs: [], contents: "Dress" },
  };
  const grant = (id: string) => ({
    ...{ id, version: 1, purpose: "handover", leg_id: null, generation: 1, status: "issued" },
    ...{ held_by: "recipient", wrong_tries: 0, wrong_tries_allowed: 5 },
    ...{ created_at: stored.created_at, expires_at: stored.expires_at },
  });
  const evidenceWith = async (reason: string, codeId: string) => {
    const parcels = vi.fn(() => Promise.resolve({ items: [{ id: "parcel-1" }] }));
    const api = {
      read: (path: string) =>
        path.startsWith("/approvals")
          ? Promise.resolve({ ...stored, reason })
          : Promise.resolve({ items: [grant(codeId)], next_cursor: null }),
      write: vi.fn(),
      parcels,
      parcel: () => Promise.resolve(parcelDto),
    } as unknown as ApiClient;
    const reader = { seesCodes: true, seesProblems: false };
    const found = await approvalsAdapter(
      api,
      reader,
      { load: () => Promise.reject(lost()) },
      UNNAMED,
    ).load("parcels", "r", new AbortController().signal);
    return { kind: found.evidence.kind, parcels };
  };

  test("is believed only when that parcel really has this code", async () => {
    expect((await evidenceWith(stored.reason, "code-1")).kind).toBe("parcel");
    expect((await evidenceWith(stored.reason, "code-of-another")).kind).toBe("otherParcel");
  });

  test("is not looked for when none is named, or two", async () => {
    for (const reason of ["Mixed up.", "Parcels 6923232124075 and 3034479935436."]) {
      const { kind, parcels } = await evidenceWith(reason, "code-1");
      expect(kind).toBe("notNamed");
      expect(parcels).not.toHaveBeenCalled();
    }
  });

  test("a number with a wrong digit is no parcel", () => {
    expect(parcelNumbersIn("Parcel 6923 2321 24057, please")).toEqual([]);
    expect(parcelNumbersIn("6923232124075 or 6923 2321 24075")).toEqual(["6923232124075"]);
  });
});

test("the list keeps those that are over for last, and its filter is in the address", () => {
  const row = (id: string, change: Partial<Request>): Request => ({ ...request, id, ...change });
  const rows = [
    row("over", { status: "lapsed", askedAt: 1 }),
    row("new", { askedAt: 3 }),
    row("old", { askedAt: 2 }),
  ];
  expect(inOrder(rows, true).map(({ id }) => id)).toEqual(["old", "new", "over"]);
  const filter = { group: "places", status: "approved" } as const;
  const query = Object.fromEntries(new URL(requestsHref(filter), "https://x.example").searchParams);
  expect(requestFilterFrom(query, ["parcels", "places"])).toEqual(filter);
  expect(requestFilterFrom(query, ["parcels"]).group).toBe("parcels");
});

describe("when the one who looks has opened too many parcels", () => {
  const until = Date.now() + 1_800_000;
  const tooMany = () => refused(429, "too_many_parcels", { retryAt: until });

  test("the evidence says so and until when, and offers no other try before then", async () => {
    await open({ ...request, evidence: { kind: "manyParcels", until } });
    expect(screen.getByText(/^You have seen as many recipients as one person may/)).toBeTruthy();
    expect(screen.getByText(/You can go on at \d\d:\d\d\./)).toBeTruthy();
    expect(screen.getByText(/^You cannot judge this without the parcel/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
    expect(approveButton()).toBeNull();
    expect(button("Decline")).toBeTruthy();
  });

  test("the reading is told apart from evidence that could not be read", async () => {
    const asked = {
      ...{ id: "r", version: 1, kind: "take_custody", subject_id: "p", reason: "Why" },
      ...{ status: "open", requested_by: COLLEAGUE, created_at: "2026-12-24T08:00:00Z" },
      ...{ expires_at: "2026-12-27T08:00:00Z", decided_by: null, decided_at: null, used_at: null },
      as_of: "2026-12-24T09:00:00Z",
    };
    const loadWith = (failure: Error) => {
      const api = {
        read: () => Promise.resolve(asked),
        parcel: () => Promise.reject(failure),
      } as unknown as ApiClient;
      const reader = { seesCodes: false, seesProblems: false };
      return approvalsAdapter(api, reader, { load: () => Promise.reject(lost()) }, UNNAMED).load(
        ...(["parcels", "r", new AbortController().signal] as const),
      );
    };
    expect((await loadWith(tooMany())).evidence).toEqual({ kind: "manyParcels", until });
    expect((await loadWith(lost())).evidence).toEqual({ kind: "unread" });
  });
});

describe("a change of a setting", () => {
  const NAME = "grants.second_person_above_value";
  const facts: SettingFacts = {
    ...{ name: NAME, description: "Declared value.", kind: "amount", currency: "KES" },
    ...{ before: "5000.00", after: "50000.00", from: null },
  };
  const evidence = { kind: "setting", setting: facts } as const;
  const asked: RequestDetails = {
    ...{ ...request, about: "change_setting", subjectId: NAME, reason: "The lawyer’s advice" },
    evidence,
  };
  const admin = { role: "system_admin", group: "settings" } as const;

  test("an administrator sees both values, and approves with what will happen", async () => {
    await open(asked, admin);
    expect(
      screen.getByText("Change “Parcel value above which one more code takes two people”"),
    ).toBeTruthy();
    expect(screen.getByText("KES 50,000")).toBeTruthy();
    expect(screen.getByText("This is ten times the value now, or more")).toBeTruthy();
    port.approve.mockResolvedValue(null);
    await press(button("Approve"));
    const dialog = within(await screen.findByRole("dialog"));
    expect(dialog.getByText(/^From now on the service works with KES.50,000\.$/)).toBeTruthy();
    expect(dialog.queryByText(/^It can be used once/)).toBeNull();
    await press(dialog.getByRole("button", { name: "Approve" }));
    expect(port.approve.mock.calls[0]?.[0]).toBe("settings");
  });

  test.each([
    [Date.now() - 86_400_000, /^From now on the service works with KES.50,000/],
    [Date.parse("2099-02-01T00:00:00Z"), /^From 1 February 2099 the service works/],
  ])("a planned day that has passed counts as now", async (from, says) => {
    await open({ ...asked, evidence: { kind: "setting", setting: { ...facts, from } } }, admin);
    await press(button("Approve"));
    expect(within(await screen.findByRole("dialog")).getByText(says)).toBeTruthy();
  });

  test("one that no longer fits can only be declined", async () => {
    await open({ ...asked, stillApplies: false }, admin);
    expect(screen.getByText(/^The setting was changed after this was asked/)).toBeTruthy();
    expect(approveButton()).toBeNull();
    expect(button("Decline")).toBeTruthy();
  });

  test("one from somebody who left is refused, with what to do", async () => {
    await open(asked, admin);
    port.approve.mockRejectedValue(refused(409, "asker_left"));
    await press(button("Approve"));
    const dialog = within(await screen.findByRole("dialog"));
    await press(dialog.getByRole("button", { name: "Approve" }));
    expect(dialog.getByText("Whoever asked does not work here any more")).toBeTruthy();
    expect(dialog.getAllByRole("button").map((one) => one.textContent)).toEqual(["Close"]);
  });

  const stored = {
    ...{ id: "r", version: 1, name: NAME, organisation_id: null, location_id: null },
    ...{
      value: "50000.00",
      setting_version: 2,
      effective_from: null,
      reason: "Why",
      status: "open",
    },
    ...{ requested_by: COLLEAGUE, created_at: "2026-12-24T08:00:00Z" },
    ...{ expires_at: "2026-12-27T08:00:00Z", decided_by: null, decided_at: null },
    as_of: "2026-12-24T09:00:00Z",
  };
  const load = (request_: object, setting: object | null) => {
    const api = {
      read: (path: string) => {
        if (path === "/setting-requests/r") return Promise.resolve(request_);
        if (path === "/settings/pricing.currency") return Promise.resolve({ value: "KES" });
        return setting ? Promise.resolve(setting) : Promise.reject(lost());
      },
    } as unknown as ApiClient;
    const reader = { seesCodes: false, seesProblems: false };
    const adapter = approvalsAdapter(api, reader, { load: () => Promise.reject(lost()) }, UNNAMED);
    return adapter.load("settings", "r", new AbortController().signal);
  };
  const setting = {
    ...{ name: NAME, description: "", kind: "amount", value: "5000.00", version: 2 },
  };

  test("fits only while the setting is as it was, and is never judged without its value", async () => {
    expect((await load(stored, setting)).stillApplies).toBe(true);
    expect((await load(stored, { ...setting, version: 3 })).stillApplies).toBe(false);
    const done = await load({ ...stored, status: "approved" }, { ...setting, version: 3 });
    expect(done.stillApplies).toBe(true);
    expect((await load(stored, null)).evidence).toEqual({ kind: "unread" });
    expect((await load({ ...stored, location_id: "p" }, setting)).evidence.kind).toBe("notShown");
  });
});

test("each role answers only what the server lets it answer", () => {
  expect(groupsFor(samplePermissions.system_admin)).toEqual(["people", "settings"]);
  expect(groupsFor(samplePermissions.support)).toEqual(["parcels"]);
  expect(groupsFor(samplePermissions.operations)).toEqual([
    "parcels",
    "places",
    "people",
    "settings",
  ]);
  expect(requestFilterFrom({}, ["settings"]).group).toBe("settings");
  expect(requestFilterFrom({ about: "parcels" }, ["settings"]).group).toBe("settings");
});

describe("a role for somebody", () => {
  const evidence = {
    kind: "role",
    role: {
      ...{ name: "Peter Kiprono", phone: "+254700000455", before: [], after: ["maintenance"] },
      isNew: true,
    },
  } as const;
  const asked: RequestDetails = {
    ...{ ...request, about: "give_role", subjectName: "Peter Kiprono", role: "maintenance" },
    ...{ askedByName: "Paul Gitonga", evidence },
  };
  const people = { role: "operations", group: "people" } as const;

  test("says who gets it, who asks by name, what it lets them do and how to be sure", async () => {
    await open(asked, people);
    expect(screen.getByText("Peter Kiprono: Maintenance")).toBeTruthy();
    expect(screen.getByText("Paul Gitonga")).toBeTruthy();
    expect(screen.getByText("Reports faults at places, and clears them")).toBeTruthy();
    expect(screen.getByText(/^Do you know this person\?/)).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/0700\s000\s455/);
    port.approve.mockResolvedValue(null);
    await press(button("Approve"));
    const dialog = within(await screen.findByRole("dialog"));
    expect(dialog.getByText(/^They are invited, and get no message/)).toBeTruthy();
    await press(dialog.getByRole("button", { name: "Approve" }));
    expect(port.approve.mock.calls[0]?.[0]).toBe("people");
  });

  test("the one it is about cannot answer, also when only the server knows", async () => {
    await open(asked, people);
    port.approve.mockRejectedValue(refused(403, "not_for_yourself"));
    await press(button("Approve"));
    const dialog = within(await screen.findByRole("dialog"));
    await press(dialog.getByRole("button", { name: "Approve" }));
    expect(dialog.getByText("This is about you")).toBeTruthy();
    await press(dialog.getByRole("button", { name: "Close" }));
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(approveButton()).toBeNull();
    expect(screen.getByText(/^This is about your own role/)).toBeTruthy();
  });

  test.each([
    ["alone", ME, "Nobody else agreed"],
    ["emergency", null, "Emergency, nobody agreed"],
  ] as const)(
    "one that was given %s is a record with nothing to answer",
    async (status, by, tag) => {
      await open({ ...asked, status, askedBy: by, askedByName: null, endsAt: null }, people);
      expect(screen.getByText(tag)).toBeTruthy();
      expect(screen.getByText(by ? "You" : "Somebody on the server")).toBeTruthy();
      expect(screen.getByText(/^This is only a record/)).toBeTruthy();
      expect(approveButton()).toBeNull();
      expect(screen.queryByRole("button", { name: /Decline|Take it back/ })).toBeNull();
    },
  );

  const item = {
    ...{ id: "r", version: 1, full_name: "Amina", phone: "+254700000431", member_id: "m" },
    ...{ present_roles: ["support"], role: "operations", reason: "Why", status: "open" },
    ...{ requested_by: COLLEAGUE, requested_by_name: "Paul Gitonga", decided_by: null },
    ...{ decided_by_name: null, decided_at: null, created_at: "2026-12-24T08:00:00Z" },
    ...{ expires_at: "2026-12-27T08:00:00Z", as_of: "2026-12-24T09:00:00Z" },
  };
  const { signal } = new AbortController();
  const adapterFor = (answers: Record<string, unknown>, seesStaff: boolean) => {
    const asks: string[] = [];
    const api = {
      read: (path: string) => {
        asks.push(path);
        return path in answers ? Promise.resolve(answers[path]) : Promise.reject(lost());
      },
    } as unknown as ApiClient;
    const reader = { seesCodes: false, seesProblems: false };
    const load = () => Promise.reject(lost());
    return {
      asks,
      adapter: approvalsAdapter(api, reader, { load }, { seesStaff, organisationId: "o" }),
    };
  };

  test.each([
    [{}, ["operations"]],
    [{ member_id: null }, ["support", "operations"]],
    [{ present_roles: ["support", "finance"] }, null],
    [{ status: "approved", present_roles: ["operations"] }, ["operations"]],
  ])("what they would have after it (%j)", async (change, after) => {
    const { adapter } = adapterFor({ "/staff-requests/r": { ...item, ...change } }, true);
    const found = await adapter.load("people", "r", signal);
    expect(found.evidence).toMatchObject({ kind: "role", role: { after } });
    expect(found.askedByName).toBe("Paul Gitonga");
  });

  test("other requests are named by looking the asker up, once, and only when that is allowed", async () => {
    const page = {
      ...{ as_of: item.as_of, next_cursor: null },
      items: ["a", "b"].map((id) => ({
        ...{ id, version: 1, name: "grants.max_tries", value: 6, reason: "Why", status: "open" },
        ...{ organisation_id: null, location_id: null, setting_version: 0, effective_from: null },
        ...{ requested_by: COLLEAGUE, created_at: item.as_of, expires_at: item.expires_at },
        ...{ decided_by: null, decided_at: null },
      })),
    };
    const person = `/staff/${COLLEAGUE}`;
    const answers = { "/setting-requests": page, [person]: { full_name: "Paul Gitonga" } };
    const seeing = adapterFor(answers, true);
    const query = { group: "settings", status: "open" } as const;
    const { requests } = await seeing.adapter.list(query, null, signal);
    expect(requests.map(({ askedByName }) => askedByName)).toEqual([
      "Paul Gitonga",
      "Paul Gitonga",
    ]);
    expect(seeing.asks.filter((path) => path === person)).toHaveLength(1);
    const blind = adapterFor(answers, false);
    const others = await blind.adapter.list(query, null, signal);
    expect(others.requests[0]?.askedByName).toBeNull();
    expect(blind.asks).not.toContain(person);
  });
});
