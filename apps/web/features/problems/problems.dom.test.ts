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
import { needsTwoPeople, problemFilterFrom, problemsHref, waysToEnd } from "./model";
import type { ProblemDetails, ProblemsPort } from "./port";
import { ProblemList } from "./ProblemList";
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
  personId: null,
  objection: null,
  unlikeCorrection: null,
  answer: null,
  ourWord: null,
  notes: [],
  reviewerName: null,
  wrote: null,
  reviewerId: ME,
  raisedAt: Date.now() - 3_600_000,
  dueAt: null,
  second: null,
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
  askSecond: vi.fn<ProblemsPort["askSecond"]>(),
  take: vi.fn<ProblemsPort["take"]>(),
  passUp: vi.fn<ProblemsPort["passUp"]>(),
  closeGap: vi.fn<ProblemsPort["closeGap"]>(),
  whomToCall: vi.fn<ProblemsPort["whomToCall"]>(),
  parcelsOf: vi.fn<ProblemsPort["parcelsOf"]>(),
  list: vi.fn<ProblemsPort["list"]>(),
  colleagues: vi.fn<ProblemsPort["colleagues"]>(),
  handOver: vi.fn<ProblemsPort["handOver"]>(),
  putDown: vi.fn<ProblemsPort["putDown"]>(),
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

const handOver: ProblemDetails = {
  ...problem,
  records: [
    {
      id: "e",
      deviceId: "device-1",
      number: 1,
      kind: "HANDOVER",
      state: "conflict",
      flags: [],
      deviceTime: null,
      receivedAt: Date.now(),
      movement: null,
      said: null,
    },
  ],
};

describe("somebody says that what we wrote down is wrong", () => {
  const wrote = {
    ...{ from: { kind: "LOCATION", id: "a" }, to: { kind: "RIDER", id: "r" }, names: {} },
    ...{ happenedAt: Date.now(), evidence: "Mary read it to me", approvalId: "r1" },
    people: [
      { id: COLLEAGUE, name: "Paul Gitonga" },
      { id: "third", name: "Ruth Wambui" },
    ],
  };
  const objected: ProblemDetails = { ...problem, kind: "unconfirmed", objection: "holder", wrote };
  const denied: ProblemDetails = {
    ...{ ...problem, kind: "unconfirmed", objection: "seller", personId: COLLEAGUE },
    parcel: {
      ...{ id: "parcel", trackingNumber: "4820991763414", status: "RETURNING" },
      lastHandoff: null,
      askedBack: { by: "OUR_STAFF", staffReason: "SELLER_ASKED" },
    },
  };

  test("a third person reads who wrote and agreed to what, and how to put it right", async () => {
    await open(objected);
    expect(
      screen.getByRole("heading", { name: "They say that they never had this parcel" }),
    ).toBeTruthy();
    expect(await screen.findByText("Paul Gitonga, Ruth Wambui")).toBeTruthy();
    expect(screen.getByText("Mary read it to me")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Someone else has it" }).getAttribute("href")).toBe(
      "/parcels/parcel/correct",
    );
    type(/^What did you find/, "The rider never came to the shop.");
    await press(button("See what will happen"));
    expect(screen.getByText("Choose what they are told.")).toBeTruthy();
    fireEvent.click(screen.getByRole("radio", { name: /Nobody knows where it is/ }));
    await press(button("See what will happen"));
    const dialog = within(await screen.findByRole("dialog"));
    await press(dialog.getByRole("button", { name: "Close the problem" }));
    expect(calls.settle.mock.calls[0]?.[0]).toMatchObject({
      ruling: "noted",
      answer: "not_found",
    });
  });

  const byOurWord: ProblemDetails = {
    ...{ ...problem, kind: "unconfirmed", objection: "recipient" },
    parcel: {
      ...{ id: "parcel", trackingNumber: "4820991763414", status: "DELIVERED" },
      ...{ lastHandoff: null, askedBack: null },
    },
    ourWord: {
      ...{ giver: { kind: "LOCATION", id: "shop" }, writtenAt: 0, objectUntil: 1 },
      people: [{ id: COLLEAGUE, name: "Paul Gitonga" }],
      ...{ said: "by_calling", saidAt: 2, isUndone: false, answer: null, mayStillChange: true },
    },
  };

  test("a recipient who never got it is told what came out, and only what the record says", async () => {
    await open(byOurWord);
    expect(
      screen.getByRole("heading", { name: "The recipient says that they never got this parcel" }),
    ).toBeTruthy();
    const back = await screen.findByRole("link", { name: "It is still where it was" });
    expect(back.getAttribute("href")).toBe("/parcels/parcel/correct");
    expect(screen.queryByRole("radio", { name: /It was seen with them/ })).toBeNull();
    fireEvent.click(screen.getByRole("radio", { name: /it was our mistake/ }));
    type(/^What did you find/, "It is on the shelf.");
    await press(button("See what will happen"));
    const dialog = within(await screen.findByRole("dialog"));
    calls.settle.mockRejectedValue(refused(409, "record_unchanged"));
    await press(dialog.getByRole("button", { name: "Close the problem" }));
    expect(await screen.findByText("The record does not say so yet")).toBeTruthy();
  });

  test("whoever wrote that the recipient has it does not decide, and once undone only closing is left", async () => {
    const { ourWord } = byOurWord;
    if (!ourWord) throw new Error("no word");
    await open({ ...byOurWord, ourWord: { ...ourWord, people: [{ id: ME, name: null }] } });
    expect(screen.getByText(/^You had a part in this/)).toBeTruthy();
    cleanup();
    await open({ ...byOurWord, ourWord: { ...ourWord, isUndone: true } });
    expect(await screen.findByText(/^It is on the record again/)).toBeTruthy();
    expect(screen.queryByRole("link", { name: "It is still where it was" })).toBeNull();
  });

  test("a parcel that has ended leads to no page that refuses", async () => {
    const parcel = { ...denied.parcel, status: "RETURNED" } as ProblemDetails["parcel"];
    await open({ ...objected, parcel });
    expect(await screen.findByText(/^Call whoever objects.*the parcel is missing/)).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Someone else has it" })).toBeNull();
  });

  test("nobody who had a part in it decides", async () => {
    await open({ ...objected, wrote: { ...wrote, people: [{ id: ME, name: null }] } });
    expect(screen.getByText(/^You had a part in this/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "See what will happen" })).toBeNull();
    cleanup();
    await open({ ...objected, wrote: null, status: "open", reviewerId: null, personId: ME });
    expect(screen.getAllByText(/^You had a part in this/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Take it" })).toBeNull();
    cleanup();
    await open({ ...denied, personId: ME });
    expect(screen.getByText(/^You had a part in this/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "See what will happen" })).toBeNull();
  });

  test("a colleague who sent it back is not taken for somebody with parcels", async () => {
    await open(denied);
    expect(await screen.findByText("The seller asked for it")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "List their parcels" })).toBeNull();
  });
});

describe("a problem goes from one person to another", () => {
  const people = [
    { id: ME, name: "Mercy Njoki", tasks: 1 },
    { id: COLLEAGUE, name: "Paul Gitonga", tasks: 2 },
  ];

  test("to somebody else in support, with what they need to know", async () => {
    await open();
    calls.colleagues.mockResolvedValue(people);
    calls.handOver.mockResolvedValue(null);
    await press(await screen.findByRole("button", { name: "Give it to a colleague" }));
    const dialog = within(await screen.findByRole("dialog"));
    expect(await dialog.findByRole("radio", { name: "Paul Gitonga, on 2 now" })).toBeTruthy();
    expect(dialog.queryByRole("radio", { name: /Mercy Njoki/ })).toBeNull();
    type(/^What was done, and what comes next/, "The shop calls back at noon.");
    await press(dialog.getByRole("button", { name: "Give it to them" }));
    expect(dialog.getByText("Choose somebody.")).toBeTruthy();
    expect(calls.handOver).not.toHaveBeenCalled();
    fireEvent.click(dialog.getByRole("radio", { name: /Paul Gitonga/ }));
    await press(dialog.getByRole("button", { name: "Give it to them" }));
    expect(calls.handOver).toHaveBeenCalledExactlyOnceWith(
      { id: "p", version: 4, to: COLLEAGUE, note: "The shop calls back at noon." },
      expect.any(String),
    );
    expect(await screen.findByText("It is with your colleague")).toBeTruthy();
  });

  test("back to everybody, and a note never holds a phone number", async () => {
    await open();
    await press(await screen.findByRole("button", { name: "Put it down" }));
    const dialog = within(await screen.findByRole("dialog"));
    type(/^What was done, and what comes next/, "Call 0722 004 321 again.");
    await press(dialog.getByRole("button", { name: "Put it down" }));
    expect(calls.putDown).not.toHaveBeenCalled();
    type(/^What was done, and what comes next/, "Nobody answered twice.");
    await press(dialog.getByRole("button", { name: "Put it down" }));
    expect(calls.putDown.mock.calls[0]?.[0]).toMatchObject({ note: "Nobody answered twice." });
  });

  test("with nobody else there it says so", async () => {
    await open();
    calls.colleagues.mockResolvedValue(people.slice(0, 1));
    await press(await screen.findByRole("button", { name: "Give it to a colleague" }));
    expect(await screen.findByText("Nobody else is in support now.")).toBeTruthy();
  });

  test("the next one reads who left what, and names who is on it", async () => {
    const said = { byName: "Paul Gitonga", toName: "Mercy Njoki", at: 0 };
    await open({
      ...{ ...problem, reviewerId: COLLEAGUE, reviewerName: "Paul Gitonga" },
      notes: [{ kind: "handed_over", text: "Ask what is on the shelf.", ...said }],
    });
    expect(await screen.findByText("Ask what is on the shelf.")).toBeTruthy();
    expect(screen.getByText("Paul Gitonga is checking this")).toBeTruthy();
  });
});

test.each([
  ["message_not_delivered", "Do they know what they have to know?", false],
  ["number_change_asked", "Is the new number really the recipient’s?", true],
  ["number_change_objected", "Who is the real recipient?", true],
  ["given_to_earlier_number", "Who has the parcel now?", true],
] as const)("%s says what to find out and where", async (kind, question, isAboutNumber) => {
  await open({ ...problem, kind });
  expect(screen.getByText(question)).toBeTruthy();
  const link = screen.queryByRole("link", { name: "Open the change of the number" });
  expect(link?.getAttribute("href") ?? null).toBe(isAboutNumber ? "/parcels/parcel/number" : null);
  expect(waysToEnd({ kind })).toEqual(["noted"]);
});

test("a late record that differs from a correction says in what", async () => {
  await open({ ...problem, kind: "not_holder", unlikeCorrection: "to" });
  expect(screen.getByText("A correction names somebody else as the one who got it")).toBeTruthy();
});

describe("a hand-over without a checked code", () => {
  test("is not one person’s to count: the first one asks", async () => {
    await open(handOver);
    calls.askSecond.mockResolvedValue(null);
    const dialog = await askToAccept();
    expect(dialog.queryByRole("button", { name: "Let it count" })).toBeNull();
    calls.load.mockResolvedValue({ ...handOver, second: { id: "r", isApproved: false } });
    await press(dialog.getByRole("button", { name: "Ask a second person" }));
    expect(calls.askSecond).toHaveBeenCalledExactlyOnceWith(
      { problemId: "p", reason: REASON },
      expect.any(String),
    );
    expect(calls.settle).not.toHaveBeenCalled();
    expect(await screen.findByText(/^Until a colleague has answered/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "See what will happen" })).toBeNull();
    expect(screen.getByRole("link", { name: "Open the request" })).toBeTruthy();
  });

  test("counts once the second one agreed, and names what they agreed to", async () => {
    await open({ ...handOver, second: { id: "r", isApproved: true } });
    calls.settle.mockResolvedValue(null);
    const dialog = await askToAccept();
    await press(dialog.getByRole("button", { name: "Let it count" }));
    expect(calls.settle.mock.calls[0]?.[0]).toMatchObject({ ruling: "accepted", approvalId: "r" });
  });

  test("can be turned down by one person", async () => {
    await open(handOver);
    calls.settle.mockResolvedValue(null);
    fireEvent.click(screen.getByRole("radio", { name: /This record is wrong/ }));
    type("What made you sure?", REASON);
    await press(button("See what will happen"));
    const dialog = within(await screen.findByRole("dialog"));
    await press(dialog.getByRole("button", { name: "Turn it down" }));
    expect(calls.settle.mock.calls[0]?.[0]).toMatchObject({ ruling: "rejected", approvalId: null });
  });

  test.each([
    ["bad_grant", "HANDOVER", true],
    ["grant_reused", "RETURN_HANDOVER", true],
    ["revoked_device", "HANDOVER", true],
    ["bad_grant", "TRANSFER", false],
    ["wrong_state", "HANDOVER", false],
    ["quarantined", "HANDOVER", false],
  ] as const)("%s of a %s takes two: %s", (kind, movement, wanted) => {
    const records = handOver.records.map((one) => ({ ...one, kind: movement }));
    expect(needsTwoPeople({ kind, records })).toBe(wanted);
  });
});

describe("a problem about a record that counts", () => {
  const movement = {
    ...{ from: { kind: "RECIPIENT", id: "p" }, to: { kind: "LOCATION", id: "shop" } },
    ...{ hasCode: false, distanceM: null, photos: 0, paperTime: null },
  };
  const records = handOver.records.map((one) => ({ ...one, kind: "PUT_BACK", movement }));

  test("is never shown as one that does not count", async () => {
    const applied = records.map((one) => ({ ...one, state: "applied" as const }));
    const placeNames = { shop: "Mama Njeri Shop" };
    await open({ ...problem, kind: "put_back", records: applied, placeNames });
    expect(screen.queryByText("Does not count")).toBeNull();
    expect(screen.getByText("Mama Njeri Shop")).toBeTruthy();
    cleanup();
    await open({ ...problem, records });
    expect(screen.getByText("Does not count")).toBeTruthy();
  });
});

describe("how a problem can end", () => {
  test("goods that were put back go on or go back, and nothing else is offered", async () => {
    await open({ ...problem, kind: "put_back", dueAt: Date.now() + 3_600_000 });
    expect(screen.getAllByRole("radio")).toHaveLength(2);
    expect(screen.queryByRole("radio", { name: /This record is right/ })).toBeNull();
    expect(screen.getByText(/^Decide by/)).toBeTruthy();
    calls.settle.mockResolvedValue(null);
    fireEvent.click(screen.getByRole("radio", { name: /It goes back to the seller/ }));
    type("What made you sure?", REASON);
    await press(button("See what will happen"));
    const dialog = within(await screen.findByRole("dialog"));
    await press(dialog.getByRole("button", { name: "Send it back" }));
    expect(calls.settle.mock.calls[0]?.[0]).toMatchObject({ ruling: "sent_back" });
  });

  test.each(["code_locked", "standing_still", "collected_after_cancel"] as const)(
    "%s ends with a note and moves no parcel",
    async (kind) => {
      await open({ ...problem, kind });
      expect(screen.queryByRole("radio")).toBeNull();
      expect(screen.getByLabelText("What did you find?")).toBeTruthy();
    },
  );

  test("a kind that this page never heard of is shown, and nothing is decided about it", async () => {
    await open({ ...problem, kind: "unknown" });
    expect(screen.getByText(/^This page does not know how such a problem ends/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "See what will happen" })).toBeNull();
    expect(screen.getByRole("button", { name: "Pass it up" })).toBeTruthy();
  });
});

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
      { id: "p", version: 4, ruling: "accepted", reason: REASON, approvalId: null },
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
      settled: {
        ruling: "rejected",
        reason: "Not theirs.",
        by: COLLEAGUE,
        byName: null,
        at: Date.now(),
      },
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
  test.each([
    ["open", "due"],
    ["resolved", "newest"],
  ] as const)("asks for the %s ones in the order %s, over every page", async (status, sort) => {
    const list = vi.fn().mockResolvedValue({ as_of: "2026-12-24T07:00:00Z", items: [] });
    const reader = {
      organisationId: "own",
      personId: ME,
      seesParcels: false,
      seesDevices: false,
      seesApprovals: false,
    };
    const { signal } = new AbortController();
    const adapter = problemsAdapter({ read: list } as unknown as ApiClient, reader);
    await adapter.list({ status, kind: null, whose: "anyone" }, "next", signal);
    expect(list.mock.calls[0]?.[2]).toMatchObject({ status, sort, cursor: "next" });
  });

  test.each(["released_in_fault", "phone_on_hold", "left_with_parcels", "rider_silent"] as const)(
    "%s ends only with a note",
    (kind) => {
      expect(waysToEnd({ kind })).toEqual(["noted"]);
      expect(needsTwoPeople({ kind, records: [] })).toBe(false);
    },
  );

  test("its filter lives in the address, and nonsense there means the usual list", () => {
    const filter = { status: "escalated", kind: "bad_grant", whose: "me" } as const;
    const query = Object.fromEntries(
      new URL(problemsHref(filter), "https://x.example").searchParams,
    );
    expect(problemFilterFrom(query)).toEqual(filter);
    expect(problemFilterFrom({ show: ["open"], kind: "constructor", whose: "you" })).toEqual({
      status: "open",
      kind: null,
      whose: "anyone",
    });
    expect(problemsHref({ status: "open", kind: null, whose: "anyone" })).toBe("/problems");
  });
});

describe("people who have to be called", () => {
  const silent: ProblemDetails = {
    ...problem,
    ...{ kind: "rider_silent", parcelId: null, deviceId: null, personId: "rider" },
  };
  const openSilent = async (shown = silent, options: StaffTesting = {}) => {
    calls.load.mockResolvedValue(shown);
    render(staffElement(createElement(ProblemPage, { port: calls, problemId: "p" }), options));
    await screen.findByText("Is the rider well?");
  };

  test("the numbers of a silent rider come on a press, in the order to call them", async () => {
    await openSilent();
    expect(calls.whomToCall).not.toHaveBeenCalled();
    expect(screen.getByText("Showing them is put on record with your name.")).toBeTruthy();
    calls.whomToCall.mockResolvedValue([
      { who: "RIDER", name: "Rider One", phone: "+254700000318" },
      { who: "NAMED_PERSON", name: null, phone: null },
      { who: "EMERGENCY", name: null, phone: "999" },
    ]);
    await press(button("Show the numbers"));
    const links = (await screen.findAllByRole("link")).map((one) => one.getAttribute("href"));
    expect(links.filter((one) => one?.startsWith("tel:"))).toEqual([
      "tel:+254700000318",
      "tel:999",
    ]);
    expect(screen.getByText("No number on record. Go on to the next.")).toBeTruthy();
    expect(document.activeElement?.textContent).toBe("Whom to call, in this order");
    expect(calls.whomToCall).toHaveBeenCalledExactlyOnceWith("p", expect.any(AbortSignal));
  });

  test("once the rider was heard of there is nobody to call, and it says so", async () => {
    await openSilent();
    calls.whomToCall.mockRejectedValue(refused(404, "not_found"));
    await press(button("Show the numbers"));
    expect(await screen.findByText(/^The rider was heard of/)).toBeTruthy();
  });

  test("numbers are only for those who decide, and only while it is open", async () => {
    await openSilent(silent, { without: ["custody_exceptions.resolve"] });
    expect(screen.queryByRole("button", { name: "Show the numbers" })).toBeNull();
    cleanup();
    const settled = {
      ruling: "noted",
      reason: "They are well.",
      by: ME,
      byName: null,
      at: 0,
    } as const;
    calls.load.mockResolvedValue({ ...silent, status: "resolved", settled });
    render(staffElement(createElement(ProblemPage, { port: calls, problemId: "p" })));
    await screen.findByText("They are well.");
    expect(screen.queryByRole("button", { name: "Show the numbers" })).toBeNull();
  });

  test("what they have by the record is listed on a press, because each one counts", async () => {
    await openSilent();
    expect(calls.parcelsOf).not.toHaveBeenCalled();
    calls.parcelsOf.mockResolvedValue({
      parcels: [{ id: "one", trackingNumber: "4820991763414", status: "IN_TRANSIT" }],
      hasMore: true,
    });
    await press(button("List their parcels"));
    expect(await screen.findByText("There are more than these.")).toBeTruthy();
    expect(document.querySelector('a[href="/parcels/one"]')).toBeTruthy();
    expect(calls.parcelsOf).toHaveBeenCalledWith("rider", expect.any(AbortSignal));
  });

  const item = (id: string, kind: string, due_at: string | null) => ({
    ...{ id, kind, due_at, version: 1, status: "open", parcel_id: null, device_id: null },
    ...{ first_missing: null, last_missing: null, detail: null, reviewer_id: null },
    ...{ ruling: null, resolution: null, resolved_by: null, resolved_at: null, person_id: null },
    created_at: "2026-12-24T06:00:00Z",
  });
  const page = (items: object[]) => ({ as_of: "2026-12-24T07:00:00Z", items, next_cursor: null });
  const reader = {
    organisationId: "own",
    personId: ME,
    seesParcels: false,
    seesDevices: false,
    seesApprovals: false,
  };
  const listWith = (read: (query: Record<string, unknown>) => object) => {
    const api = {
      read: (_: string, __: AbortSignal, query: Record<string, unknown>) =>
        Promise.resolve().then(() => read(query)),
    } as unknown as ApiClient;
    const port = problemsAdapter(api, reader);
    const filter = { status: "open", kind: null, whose: "anyone" } as const;
    return render(staffElement(createElement(ProblemList, { port, filter, onFilter: vi.fn() })));
  };

  test("the views say how many there are, and an unread count is not none", async () => {
    const line = {
      kind: "bad_grant",
      overdue: 1,
      nobody_on_it: 0,
      oldest_at: "",
      next_due_at: null,
    };
    const read = vi.fn((path: string): Promise<object> =>
      path.endsWith("/counts")
        ? Promise.resolve({
            items: [
              { ...line, status: "open", count: 120, mine: 0 },
              { ...line, status: "in_review", count: 7, mine: 3 },
            ],
          })
        : Promise.resolve(page([])),
    );
    const port = problemsAdapter({ read } as unknown as ApiClient, reader);
    const shown = { status: "open", kind: null, whose: "me" } as const;
    const list = () => createElement(ProblemList, { port, filter: shown, onFilter: vi.fn() });
    render(staffElement(list()));
    expect(await screen.findByRole("button", { name: "Waiting (120)" })).toBeTruthy();
    expect(screen.getByRole("button", { name: "Mine (3)" })).toBeTruthy();
    expect(screen.getByText("2 should have been decided by now.")).toBeTruthy();
    expect(screen.getByText(/^Nothing here is yours/)).toBeTruthy();
    expect(read.mock.calls.map((call) => (call as unknown[])[2])).toContainEqual(
      expect.objectContaining({ reviewer_id: ME, sort: "due" }),
    );
    cleanup();
    read.mockImplementation((path: string) =>
      path.endsWith("/counts") ? Promise.reject(lost()) : Promise.resolve(page([])),
    );
    render(staffElement(list()));
    expect(await screen.findByText(/^We could not count them/)).toBeTruthy();
    expect(screen.getByRole("button", { name: "Waiting" })).toBeTruthy();
  });

  test("a call that cannot wait stands before older problems, the first due first", async () => {
    listWith(({ kind }) =>
      kind === "rider_silent"
        ? page([item("later", "rider_silent", "2099-01-01T08:00:00Z")])
        : kind === "code_locked"
          ? page([item("late", "code_locked", "2026-12-24T06:30:00Z")])
          : page([item("old", "bad_grant", null)]),
    );
    const first = within(await screen.findByRole("region", { name: "Call these first" }));
    const links = first.getAllByRole("link").map((one) => one.getAttribute("href"));
    expect(links[0]).toBe("/problems/late");
    expect(new Set(links)).toEqual(new Set(["/problems/late", "/problems/later"]));
    expect(first.getByText(/^Should have been called by/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Open the first one" }).getAttribute("href")).toBe(
      "/problems/late",
    );
  });

  test("when the calls could not be read the list still shows, and says so", async () => {
    listWith(({ kind }) => {
      if (kind) throw refused(503, "unavailable");
      return page([item("old", "bad_grant", null)]);
    });
    expect(await screen.findByText(/^We could not read which calls cannot wait/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Open the first one" })).toBeTruthy();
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
    ...{ notes: [], answer: null, reviewer_name: null, resolved_by_name: null },
    events: [event],
    holders: [
      { id: "l", kind: "LOCATION", name: "Nakuru", area: "Nakuru" },
      { id: "r", kind: "RIDER", name: null, area: null },
    ],
  };
  const read = vi.fn((path: string): Promise<object> =>
    path.startsWith("/custody-exceptions") ? Promise.resolve(stored) : Promise.reject(lost()),
  );
  const parcel = vi.fn(() => Promise.reject(refused(404, "not_found")));
  const api = { read, write: vi.fn(), parcel } as unknown as ApiClient;
  const signal = () => new AbortController().signal;

  test("facts of any shape and records that cannot be read beside it do not break the page", async () => {
    read.mockClear();
    const all = {
      organisationId: "own",
      personId: ME,
      seesParcels: true,
      seesDevices: true,
      seesApprovals: true,
    };
    const found = await problemsAdapter(api, all).load("p", signal());
    expect(found).toMatchObject({ parcel: null, device: null, placeNames: { l: "Nakuru" } });
    expect(found.records[0]).toMatchObject({ movement: null, number: 3 });
  });

  test("a kind and an ending from a newer server do not pass for one that is known", async () => {
    const all = {
      organisationId: "own",
      personId: ME,
      seesParcels: false,
      seesDevices: false,
      seesApprovals: true,
    };
    const api = {
      read: () =>
        Promise.resolve({
          ...stored,
          kind: "made_later",
          status: "resolved",
          ruling: "made_later_too",
        }),
    } as unknown as ApiClient;
    const found = await problemsAdapter(api, all).load("p", signal());
    expect(found.kind).toBe("unknown");
    expect(found.settled?.ruling).toBeNull();
  });

  test("a request that ran out or is about another problem is not taken for this one", async () => {
    const asked = {
      ...{ id: "r", subject_id: "p", expires_at: "2026-12-24T09:00:00Z", status: "approved" },
    };
    const secondOf = async (request: object) => {
      const api = {
        read: (path: string, _: AbortSignal, query: { status?: string }) =>
          Promise.resolve(
            path.startsWith("/approvals")
              ? {
                  as_of: "2026-12-24T07:00:00Z",
                  items: query.status === "approved" ? [{ ...asked, ...request }] : [],
                }
              : { ...stored, events: [{ ...event, kind: "HANDOVER" }] },
          ),
      } as unknown as ApiClient;
      const one = {
        organisationId: "own",
        personId: ME,
        seesParcels: false,
        seesDevices: false,
        seesApprovals: true,
      };
      return (await problemsAdapter(api, one).load("p", signal())).second;
    };
    expect(await secondOf({})).toEqual({ id: "r", isApproved: true });
    expect(await secondOf({ expires_at: "2026-12-24T06:59:00Z" })).toBeNull();
    expect(await secondOf({ subject_id: "other" })).toBeNull();
  });

  test("asks for nothing this person may not see", async () => {
    read.mockClear();
    parcel.mockClear();
    const none = {
      organisationId: "own",
      personId: ME,
      seesParcels: false,
      seesDevices: false,
      seesApprovals: false,
    };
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
