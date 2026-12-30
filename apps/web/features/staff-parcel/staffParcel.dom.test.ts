// @vitest-environment happy-dom
import type { GrantItem } from "@easylocker/contracts";
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { createTimeFormat } from "../../lib/format/values";
import { createTranslator } from "../../lib/i18n/translate";
import { button, lost, press, refused, setScreen, type } from "../../lib/testing/page";
import { staffElement, type StaffTesting } from "../../lib/testing/staff";
import { byOurWord, code, disagreeing, parcel, story } from "../demo/staff/story";
import { Find } from "../find/Find";
import { whatWasTyped } from "../find/model";
import type { ParcelListPort } from "../parcels/port";
import { codeRecords, staffParcelAdapter } from "./adapter";
import { storyEvents } from "./model";
import type { ParcelStory, StaffParcelPort } from "./port";
import { StaffParcel } from "./StaffParcel";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/parcels/p",
}));

const port = {
  load: vi.fn<StaffParcelPort["load"]>(),
  sendAgain: vi.fn<StaffParcelPort["sendAgain"]>(),
  replace: vi.fn<StaffParcelPort["replace"]>(),
  sendBack: vi.fn<StaffParcelPort["sendBack"]>(),
  askSecond: vi.fn<StaffParcelPort["askSecond"]>(),
  contact: vi.fn<StaffParcelPort["contact"]>(),
  neverGotIt: vi.fn<StaffParcelPort["neverGotIt"]>(),
};

async function open(
  shown: ParcelStory = story,
  options: StaffTesting & { approval?: string } = {},
) {
  port.load.mockResolvedValue(shown);
  const { approval = null, ...staff } = options;
  render(
    staffElement(createElement(StaffParcel, { port, parcelId: "p", approvalId: approval }), staff),
  );
  await screen.findByText("Its story, newest first");
}
const dialog = async () => within(await screen.findByRole("dialog"));

beforeEach(() => {
  setScreen("wide");
  vi.resetAllMocks();
});
afterEach(cleanup);

describe("after opening too many parcels", () => {
  const tooMany = (wait: number) =>
    refused(429, "too_many_parcels", { retryAt: Date.now() + wait });
  const expectNoMoreReads = async (load: { mock: { calls: unknown[] } }) => {
    const before = load.mock.calls.length;
    await new Promise((resolve) => setTimeout(resolve, 50));
    expect(load.mock.calls.length).toBe(before);
  };
  const TITLE = /^You have seen as many recipients as one person may/;

  test("a new parcel says when to go on, and asks again only when somebody does", async () => {
    port.load.mockRejectedValue(tooMany(1_800_000));
    render(staffElement(createElement(StaffParcel, { port, parcelId: "p", approvalId: null })));
    expect(await screen.findByText(TITLE)).toBeTruthy();
    expect(screen.getByText(/^You can go on at \d\d:\d\d\.$/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Try again" })).toBeNull();
    await expectNoMoreReads(port.load);
    cleanup();
    port.load.mockRejectedValue(tooMany(-1));
    render(staffElement(createElement(StaffParcel, { port, parcelId: "p", approvalId: null })));
    expect(await screen.findByText("You can go on now.")).toBeTruthy();
    port.load.mockResolvedValue(story);
    await press(button("Try again"));
    expect(await screen.findByText("Its story, newest first")).toBeTruthy();
  });

  test("the parcel that is open stays on the page when it cannot be read again", async () => {
    await open({ ...story, asOf: Date.now() - 3_600_000 });
    port.load.mockRejectedValue(tooMany(1_800_000));
    await press(button("Refresh"));
    expect(await screen.findByText(TITLE)).toBeTruthy();
    expect(screen.getByText("Its story, newest first")).toBeTruthy();
    expect(screen.queryByText(/Check your network/)).toBeNull();
  });

  test("a search keeps what was typed", async () => {
    const load = vi.fn<ParcelListPort["load"]>().mockRejectedValue(tooMany(1_800_000));
    render(staffElement(createElement(Find, { port: { load } as unknown as ParcelListPort })));
    type("Parcel number, phone number or name", "Wanjala");
    await press(button("Find"));
    expect(await screen.findByText(TITLE)).toBeTruthy();
    expect(
      screen.getByLabelText<HTMLInputElement>("Parcel number, phone number or name").value,
    ).toBe("Wanjala");
    await expectNoMoreReads(load);
  });
});

describe("reading a parcel", () => {
  test("a phone number is hidden until it is asked for", async () => {
    await open();
    expect(document.body.textContent).toContain("Hidden");
    expect(document.body.textContent).not.toContain("412");
    expect(port.contact).not.toHaveBeenCalled();
    port.contact.mockResolvedValue({ phone: "+254700000412", email: null });
    await press(button("Show the number"));
    expect(document.body.textContent).toMatch(/0700\s000\s412/);
    expect(port.contact).toHaveBeenCalledTimes(1);
  });

  test("a record that waits for a decision is said first and keeps its place in the story", async () => {
    await open(disagreeing);
    expect(screen.getByText("1 problem about this parcel waits for someone")).toBeTruthy();
    expect(screen.getByText("Waits for a decision")).toBeTruthy();
  });

  test("what could not be read is never shown as nothing", async () => {
    await open({ ...story, codes: null, problems: null });
    expect(screen.getByText(/^The codes of this parcel could not be read/)).toBeTruthy();
    expect(screen.getByText(/^We could not check whether records disagree/)).toBeTruthy();
  });

  test("a correction typed with an earlier minute still stands after what it corrects", () => {
    const last = parcel.handoffs.at(-1);
    if (!last) throw new Error("The sample parcel has hand-offs");
    const typed = { ...last, occurredAt: parcel.bookedAt - 30_000, isCorrection: true };
    const corrected = { ...parcel, handoffs: [...parcel.handoffs, typed] };
    const words = createTranslator("en");
    const shown = storyEvents(
      { ...story, codes: null, parcel: corrected },
      words,
      createTimeFormat("en", "Africa/Nairobi"),
    );
    expect(shown.map(({ key }) => key)).toEqual(["handoff-2", "handoff-1", "handoff-0", "booked"]);
  });

  test("what two people wrote down later is marked as a correction, not as a hand-over", async () => {
    const [first] = parcel.handoffs;
    if (!first) throw new Error("The sample parcel has hand-offs");
    const handoffs = [{ ...first, isCorrection: true }];
    await open({ ...story, parcel: { ...parcel, handoffs } });
    expect(screen.getByText("Corrected later")).toBeTruthy();
    expect(screen.getByText(/^No device reported this/)).toBeTruthy();
  });

  test("the story is newest first, and things of one minute keep the order they were recorded", () => {
    const { t, plural, language } = createTranslator("en");
    const at = parcel.bookedAt;
    const [first] = parcel.handoffs;
    if (!first) throw new Error("The sample parcel has hand-offs");
    const handoffs = [
      { ...first, movement: "COLLECT" as const, occurredAt: at },
      { ...first, movement: "TRANSFER" as const, occurredAt: at },
    ];
    const events = storyEvents(
      { ...story, codes: null, problems: null, parcel: { ...parcel, handoffs } },
      { t, plural, language },
      createTimeFormat("en", "Africa/Nairobi"),
    );
    expect(events.map(({ title }) => title)).toEqual([
      "Passed on",
      "Collected from the seller",
      "Booked",
    ]);
  });

  test("a hand-off heard of late says when, by our clock", async () => {
    const late = parcel.handoffs.map((one) => ({ ...one, recordedAt: one.occurredAt + 7_200_000 }));
    await open({ ...story, parcel: { ...parcel, handoffs: late } });
    expect(screen.getAllByText("Heard late")).toHaveLength(2);
  });
});

describe("codes", () => {
  test("who has it, the codes and the number stand above the story, for somebody on a call", async () => {
    await open(story, { role: "support" });
    const titles = screen.getAllByRole("heading", { level: 2 }).map((one) => one.textContent);
    expect(titles.indexOf("Codes now")).toBe(titles.indexOf("Who has it now") + 1);
    expect(titles.indexOf("Recipient")).toBeLessThan(titles.indexOf("Its story, newest first"));
  });

  test("only the newest code of a hand-off can be acted on, and never without the permission", async () => {
    await open();
    expect(screen.getAllByRole("button", { name: "Make a new code" })).toHaveLength(1);
    cleanup();
    await open(story, { without: ["access_grants.manage"] });
    expect(screen.queryByRole("button", { name: /code/ })).toBeNull();
  });

  test("a new code needs a reason, says the old one may still work, and is asked for once", async () => {
    await open();
    port.replace.mockResolvedValue(null);
    await press(button("Make a new code"));
    const asked = await dialog();
    expect(asked.getByText(/without a network may accept the old code/)).toBeTruthy();
    await press(asked.getByRole("button", { name: "Make and send it" }));
    expect(asked.getByText("Choose one first.")).toBeTruthy();
    expect(port.replace).not.toHaveBeenCalled();
    fireEvent.click(asked.getByRole("radio", { name: "Someone else saw it" }));
    await press(asked.getByRole("button", { name: "Make and send it" }));
    expect(port.replace).toHaveBeenCalledExactlyOnceWith(
      {
        codeId: code.id,
        version: code.version,
        reason: "seen_by_others",
        isPersonChecked: false,
        approvalId: null,
      },
      expect.any(String),
    );
  });

  test("when it takes two people the first one asks, and names the parcel for the second", async () => {
    await open();
    port.replace.mockRejectedValue(refused(409, "two_people_needed"));
    port.askSecond.mockResolvedValue({ approvalId: "a" });
    await press(button("Make a new code"));
    const asked = await dialog();
    fireEvent.click(asked.getByRole("radio", { name: "It is locked after wrong tries" }));
    await press(asked.getByRole("button", { name: "Make and send it" }));
    await press(asked.getByRole("button", { name: "Ask a second person" }));
    type("Why is one more code right?", "Called them back.");
    const second = screen.getAllByRole("button", { name: "Ask a second person" }).at(-1);
    if (!second) throw new Error("The second question is open");
    await press(second);
    expect(port.askSecond).toHaveBeenCalledWith(
      {
        kind: "extra_code",
        subjectId: code.id,
        reason: "Parcel 6923\u00a02321\u00a024075. Called them back.",
      },
      expect.any(String),
    );
    expect(await screen.findByText("A second person has to answer now")).toBeTruthy();
  });

  test("after a lost answer a newer code tells that it moved, though the parcel did not", async () => {
    await open();
    port.replace.mockRejectedValue(lost());
    await press(button("Make a new code"));
    const asked = await dialog();
    fireEvent.click(asked.getByRole("radio", { name: "It does not work" }));
    await press(asked.getByRole("button", { name: "Make and send it" }));
    port.load.mockResolvedValue({
      ...story,
      codes: {
        items: [
          { ...code, id: "new", turn: 3 },
          { ...code, version: 4 },
        ],
        hasMore: false,
      },
    });
    await press(asked.getByRole("button", { name: "See what happened" }));
    expect(await screen.findByText("The record changed after you asked")).toBeTruthy();
  });

  test("a lost message is looked for first, and repeating it is the same request", async () => {
    await open();
    port.sendAgain.mockRejectedValue(lost());
    await press(button("Send this code again"));
    const asked = await dialog();
    fireEvent.click(asked.getByRole("radio", { name: "It never arrived" }));
    await press(asked.getByRole("button", { name: "Send it again" }));
    expect(asked.getAllByRole("button").map((one) => one.textContent)).toEqual([
      "See what happened",
      "Ask again. It happens once at most",
      "Close",
    ]);
    await press(asked.getByRole("button", { name: "Close" }));
    expect(await screen.findByText(/This page cannot show whether it happened/)).toBeTruthy();

    await press(button("Send this code again"));
    const again = await dialog();
    expect(again.getAllByRole("button")[0]?.textContent).toBe("See what happened");
    port.sendAgain.mockResolvedValue(null);
    await press(again.getByRole("button", { name: "Ask again. It happens once at most" }));
    const [first, second] = port.sendAgain.mock.calls;
    expect(second).toEqual(first);
    expect(port.sendAgain).toHaveBeenCalledTimes(2);
  });

  test("a second person who may already be asked is looked for in the approvals", async () => {
    const failed = { ...story, parcel: { ...parcel, status: "RETURNING" as const } };
    await open(failed, { role: "operations" });
    port.askSecond.mockRejectedValue(lost());
    await press(button("Ask to take it into our care"));
    const asked = await dialog();
    fireEvent.change(asked.getByRole("textbox"), { target: { value: "The seller is gone." } });
    await press(asked.getByRole("button", { name: "Ask a second person" }));
    expect(asked.getByRole("link", { name: "See what happened" }).getAttribute("href")).toBe(
      "/approvals",
    );
    expect(asked.queryByRole("button", { name: "Ask a second person" })).toBeNull();
  });

  test("an approval from the address is sent with the code, for the server to judge", async () => {
    await open(story, { approval: "approval-1" });
    port.replace.mockResolvedValue(null);
    await press(button("Make a new code"));
    const asked = await dialog();
    fireEvent.click(asked.getByRole("radio", { name: "It does not work" }));
    await press(asked.getByRole("button", { name: "Make and send it" }));
    expect(port.replace.mock.calls[0]?.[0].approvalId).toBe("approval-1");
  });
});

describe("reading from the server", () => {
  const grant: GrantItem = {
    id: "g",
    parcel_id: "p",
    version: 1,
    purpose: "handover",
    leg_id: "leg",
    generation: 1,
    status: "issued",
    held_by: "recipient",
    wrong_tries: 0,
    wrong_tries_allowed: 5,
    created_at: "2026-12-24T06:00:00Z",
    expires_at: "2026-12-27T06:00:00Z",
  };

  test("a code counts as replaced only by a later one of the same hand-off", () => {
    const codes = codeRecords([
      { ...grant, id: "b", generation: 2 },
      { ...grant, id: "a" },
      { ...grant, id: "other", purpose: "return" },
    ]);
    expect(codes.map(({ id, isReplaced }) => [id, isReplaced])).toEqual([
      ["b", false],
      ["a", true],
      ["other", false],
    ]);
  });

  test("asking for a second person is told apart from being the first", async () => {
    const write = () => Promise.reject(refused(409, "second_person_needed"));
    const api = { read: vi.fn(), write } as unknown as ApiClient;
    const made = staffParcelAdapter(api, { seesCodes: true, seesProblems: true }).replace(
      { codeId: "g", version: 1, reason: "expired", isPersonChecked: true, approvalId: null },
      "key",
    );
    await expect(made).rejects.toMatchObject({ problem: { code: "two_people_needed" } });
  });
});

test.each([
  ["6923 2321 24075", "tracking"],
  ["6923 2321 24057", "mistyped"],
  ["692323212407", "mistyped"],
  ["0700 000 412", "phone"],
  ["+254700000412", "phone"],
  ["0412", "phone"],
  ["Achieng", "other"],
  ["E7K4 MQ29", "other"],
])("%s is taken for %s", (text, wanted) => {
  expect(whatWasTyped(text)).toBe(wanted);
});

describe("a delivery that only our staff wrote down", () => {
  const word = { ...byOurWord, objectUntil: Date.now() + 3_600_000 };
  const delivered = { ...story, parcel: { ...parcel, status: "DELIVERED" as const } };

  test("says so, and support writes down that the recipient called and never got it", async () => {
    await open({ ...delivered, ourWord: word });
    expect(await screen.findByText("Delivered by our word")).toBeTruthy();
    expect(screen.getByText(/by Paul Gitonga, Ruth Wambui\. .*Until then nothing/)).toBeTruthy();
    await press(button("The recipient says they never got it"));
    const asked = await dialog();
    await press(asked.getByRole("button", { name: "They never got it" }));
    expect(port.neverGotIt).not.toHaveBeenCalled();
    type("What did they say?", "Was at work that day.");
    port.neverGotIt.mockResolvedValue(null);
    port.load.mockResolvedValue({
      ...delivered,
      ourWord: { ...word, said: "by_calling", saidAt: 1 },
    });
    await press(asked.getByRole("button", { name: "They never got it" }));
    expect(port.neverGotIt).toHaveBeenCalledExactlyOnceWith(
      { parcelId: parcel.id, note: "Was at work that day." },
      expect.any(String),
    );
    expect(await screen.findByText("It is written down that they never got it")).toBeTruthy();
    expect(
      screen.queryByRole("button", { name: "The recipient says they never got it" }),
    ).toBeNull();
  });

  test.each([
    [{ objectUntil: 1, mayStillChange: false }, /The recipient can still call/],
    [{ objectUntil: 1 }, /but it is not final/],
    [{ said: "on_the_page" as const }, /Somebody who had no part in it decides/],
    [{ isUndone: true, said: "on_the_page" as const }, /as where it was before/],
  ])("%j is said in words", async (change, words) => {
    await open({ ...delivered, ourWord: { ...word, ...change } });
    expect(await screen.findByText(words)).toBeTruthy();
  });

  test("a delivery with a code says nothing of the kind", async () => {
    await open(delivered);
    expect(screen.queryByText("Delivered by our word")).toBeNull();
  });
});
