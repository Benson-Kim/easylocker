// @vitest-environment happy-dom
import "../../lib/i18n/holders";

import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { createTranslator } from "../../lib/i18n/translate";
import { button, field, lost, press, refused, setScreen, type } from "../../lib/testing/page";
import { ME, staffElement, type StaffTesting } from "../../lib/testing/staff";
import { byOurWord, disagreeing, parcel, story } from "../demo/staff/story";
import { holdersAdapter } from "./adapter";
import { CorrectHolder } from "./CorrectHolder";
import { GiveToRider } from "./GiveToRider";
import { choiceWords, correctableTo, momentOf, notBefore } from "./model";
import type { Choice, HolderFacts, HoldersPort } from "./port";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

const choice = (id: string, name: string, phoneEnd: string | null = null): Choice => ({
  ...{ id, name, detail: "Mwendo", phoneEnd },
});
const facts: HolderFacts = {
  asOf: Date.now(),
  version: 7,
  story: { ...story, asOf: Date.now() },
  places: [choice("nakuru", "Nakuru"), choice("park", "Bus Park")],
  hasEveryPlace: false,
  sellerId: "s",
  riders: [choice("r1", "Kevin", "431"), choice("r2", "Kevin", "977"), choice(ME, "Me")],
  waiting: [],
};
const port = {
  forCorrection: vi.fn<HoldersPort["forCorrection"]>(),
  forRider: vi.fn<HoldersPort["forRider"]>(),
  write: vi.fn<HoldersPort["write"]>(),
  giveToRider: vi.fn<HoldersPort["giveToRider"]>(),
  contact: vi.fn<HoldersPort["contact"]>(),
};
const onAsked = vi.fn();

async function open(shown: Partial<HolderFacts> = {}, options: StaffTesting = {}) {
  port.forCorrection.mockResolvedValue({ ...facts, ...shown });
  render(staffElement(createElement(CorrectHolder, { port, parcelId: "p", onAsked }), options));
  await screen.findByText(/^For when no device can say it/);
}

async function pick(label: string, line: RegExp) {
  fireEvent.mouseDown(field(label));
  const lines = await screen.findAllByText(line, { selector: ".ant-select-item-option-content" });
  fireEvent.click(lines[0] as HTMLElement);
}

const EVIDENCE = /^What did you see or hear/;
function fill(day = "2026-01-05") {
  type("Day", day);
  type("Time", "09:30");
  fireEvent.click(screen.getByLabelText("I have seen a photo of the label"));
  type(EVIDENCE, "Mary read it to me");
}
const review = async () => {
  await press(button("See what will happen"));
  return within(await screen.findByRole("dialog"));
};
const old = {
  ...parcel,
  bookedAt: Date.parse("2026-01-01T06:00:00Z"),
  handoffs: parcel.handoffs.map((one, at) => ({
    ...one,
    occurredAt: Date.parse("2026-01-02T06:00:00Z") + at,
  })),
};

beforeEach(() => {
  setScreen("wide");
  vi.resetAllMocks();
});
afterEach(cleanup);

describe("writing down who has a parcel", () => {
  test("asks a colleague about exactly one holder, one moment and one word", async () => {
    await open({ story: { ...facts.story, parcel: old } });
    fireEvent.click(screen.getByLabelText(/^A place/));
    await pick("Which place?", /^Bus Park/);
    fill();
    const dialog = await review();
    expect(dialog.getByText(/^Ask a colleague to agree: Bus Park, Mwendo has it\?$/)).toBeTruthy();
    expect(dialog.getByText("Until then the record says: Nakuru.")).toBeTruthy();
    port.write.mockResolvedValue({ approvalId: "a" });
    await press(dialog.getByRole("button", { name: "Ask a colleague" }));
    expect(port.write.mock.calls[0]?.[0]).toEqual({
      parcelId: parcel.id,
      to: { kind: "LOCATION", id: "park" },
      happenedAt: Date.parse("2026-01-05T06:30:00Z"),
      evidence: "I have seen a photo of the label. Mary read it to me",
      hasAskedBuyer: false,
      correctsLastHandoff: false,
    });
    expect(onAsked).toHaveBeenCalledWith("a");
  });

  test("tells two riders of one name apart, and never offers yourself", async () => {
    await open();
    fireEvent.click(screen.getByLabelText(/^A rider/));
    fireEvent.mouseDown(field("Which rider?"));
    expect(await screen.findAllByText("Kevin, Mwendo, phone ends in 431")).toBeTruthy();
    expect(screen.queryByText(/^Me, /)).toBeNull();
    expect(screen.getByText(/^You are not in this list/)).toBeTruthy();
  });

  test("a rider without a working phone can really have it, so the words do not send you away", async () => {
    const [first, ...others] = facts.riders ?? [];
    if (!first) throw new Error("There are riders");
    await open({ riders: [{ ...first, canFetchCodes: false }, ...others] });
    fireEvent.click(screen.getByLabelText(/^A rider/));
    await pick("Which rider?", /431$/);
    expect(
      screen.getByText(/^It may be lost or on hold\. If they really have the parcel/),
    ).toBeTruthy();
    expect(screen.queryByText(/Choose somebody else/)).toBeNull();
  });

  test("nothing is asked before the recipient was called, and a payment is named first", async () => {
    const unpaid = {
      ...old,
      payOnDelivery: { minor: 50_000, currency: "KES" },
      payOnDeliveryStatus: "EXPECTED",
    } as const;
    await open({ story: { ...facts.story, parcel: unpaid } });
    fireEvent.click(screen.getByLabelText(/^The recipient/));
    expect(screen.getByText("The payment is still open")).toBeTruthy();
    fill();
    await press(button("See what will happen"));
    expect(screen.getByText(/^Call the recipient first/)).toBeTruthy();
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  test.each([
    ["2030-01-01", "That is still to come."],
    ["2025-01-01", "That is before the parcel was booked."],
    ["", "Say on which day and at what time."],
  ])("a moment on %s is not taken", async (day, words) => {
    await open({ story: { ...facts.story, parcel: old } });
    fireEvent.click(screen.getByLabelText(/^A place/));
    fill(day);
    await press(button("See what will happen"));
    expect(screen.getByText(words)).toBeTruthy();
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  test("a time before the last hand-over is asked about, and only then said to be wrong", async () => {
    const late = old.handoffs.map((one) => ({
      ...one,
      occurredAt: Date.parse("2026-01-05T06:30:20Z") + 3_600_000,
    }));
    await open({ story: { ...facts.story, parcel: { ...old, handoffs: late } } });
    fireEvent.click(screen.getByLabelText(/^A place/));
    await pick("Which place?", /^Bus Park/);
    fill();
    expect(screen.getByText("The record says that it changed hands after that")).toBeTruthy();
    await press(button("See what will happen"));
    expect(screen.getByText(/^Correct the time, or say that/)).toBeTruthy();
    expect(screen.queryByRole("dialog")).toBeNull();
    fireEvent.click(screen.getByLabelText(/^That last hand-over is itself wrong/));
    const dialog = await review();
    expect(dialog.getByText(/^It says as well that the last hand-over/)).toBeTruthy();
    port.write.mockResolvedValue({ approvalId: "a" });
    await press(dialog.getByRole("button", { name: "Ask a colleague" }));
    expect(port.write.mock.calls[0]?.[0]).toMatchObject({ correctsLastHandoff: true });
  });

  test("the same minute as the last hand-over is not before it", () => {
    const last = Date.parse("2026-01-05T06:30:20.500Z");
    expect(notBefore(Date.parse("2026-01-05T06:30:00Z"), last)).toBe(last + 1);
    expect(notBefore(Date.parse("2026-01-05T06:29:00Z"), last)).toBeLessThan(last);
    expect(notBefore(last + 60_000, last)).toBe(last + 60_000);
  });

  test("two at once are kept apart: the one that waits comes first", async () => {
    await open({ waiting: [{ approvalId: "a1", isAgreed: false }] });
    expect(screen.getByRole("link", { name: "Open the request" }).getAttribute("href")).toBe(
      "/approvals/a1",
    );
    expect(screen.queryByText("How do you know?")).toBeNull();
  });

  test("a record that waits for a decision is pointed to, and an ended parcel is left alone", async () => {
    await open({ story: { ...disagreeing, asOf: Date.now() } });
    expect(screen.getByText("A record about this parcel waits for a decision")).toBeTruthy();
    cleanup();
    await open({ story: { ...facts.story, parcel: { ...parcel, status: "DELIVERED" } } });
    expect(screen.getByText(/^This parcel has ended/)).toBeTruthy();
    expect(screen.queryByText("How do you know?")).toBeNull();
  });

  test("a lost answer repeats with the same key", async () => {
    await open({ story: { ...facts.story, parcel: old } });
    fireEvent.click(screen.getByLabelText(/^A place/));
    await pick("Which place?", /^Bus Park/);
    fill();
    const dialog = await review();
    port.write.mockRejectedValue(lost());
    await press(dialog.getByRole("button", { name: "Ask a colleague" }));
    await press(dialog.getByRole("button", { name: /^Ask again/ }));
    expect(port.write.mock.calls[1]?.[1]).toBe(port.write.mock.calls[0]?.[1]);
  });

  test("whoever may not settle problems only reads", async () => {
    await open({}, { without: ["custody_exceptions.resolve"] });
    expect(screen.getByText(/^Support writes this down/)).toBeTruthy();
    expect(screen.queryByText("How do you know?")).toBeNull();
  });
});

test("a delivery is not undone here, nor goods in our own care", () => {
  const with_ = (kind: "RECIPIENT" | "OPERATOR" | "RIDER") => {
    const last = parcel.handoffs.at(-1);
    if (!last) throw new Error("The sample parcel has hand-offs");
    return { ...parcel, handoffs: [{ ...last, to: { ...last.to, kind } }] };
  };
  expect(correctableTo(with_("RECIPIENT"))).toEqual([]);
  expect(correctableTo(with_("OPERATOR"))).toEqual([]);
  expect(correctableTo(with_("RIDER"))).toContain("RECIPIENT");
  expect(correctableTo({ ...parcel, handoffs: [] })).toEqual(["LOCATION", "RIDER"]);
});

test("a day and an hour are those of Nairobi", () => {
  expect(momentOf("2026-12-24", "00:05")).toBe(Date.parse("2026-12-23T21:05:00Z"));
  expect(momentOf("2026-12-24", "")).toBeNull();
});

describe("giving a parcel to a rider", () => {
  async function openGive(options: StaffTesting = {}) {
    const going = { ...facts.story, parcel: { ...parcel, status: "RETURNING" } as const };
    port.forRider.mockResolvedValue({ ...facts, story: going });
    const page = createElement(GiveToRider, { port, parcelId: "p" });
    render(staffElement(page, { role: "operations", ...options }));
    await screen.findByText(/^Names who carries it/);
  }

  test("names one rider about the version that was seen", async () => {
    await openGive();
    await press(button("See what will happen"));
    expect(screen.getByText("Choose one from the list.")).toBeTruthy();
    await pick("A rider", /977$/);
    const dialog = await review();
    port.giveToRider.mockResolvedValue(null);
    await press(dialog.getByRole("button", { name: "Give it to this rider" }));
    expect(port.giveToRider.mock.calls[0]?.[0]).toEqual({
      ...{ parcelId: "p", version: 7, riderId: "r2" },
    });
    expect(await screen.findByText("The rider is named")).toBeTruthy();
  });

  test("a rider without a working phone is pointed out, and nobody names themselves", async () => {
    const [first, ...others] = facts.riders ?? [];
    if (!first) throw new Error("There are riders");
    const known = { ...facts, riders: [{ ...first, canFetchCodes: false }, ...others] };
    port.forRider.mockResolvedValue({
      ...known,
      story: { ...facts.story, parcel: { ...parcel, status: "RETURNING" } },
    });
    const page = createElement(GiveToRider, { port, parcelId: "p" });
    render(staffElement(page, { role: "operations" }));
    await screen.findByText("You are not in this list. A colleague names you.");
    await pick("A rider", /431$/);
    expect(screen.getByText("We know of no working phone of this rider")).toBeTruthy();
    await press(button("See what will happen"));
    expect(screen.getByText("This rider cannot be sent now. Choose somebody else.")).toBeTruthy();
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  test("support cannot", async () => {
    await openGive({ role: "support" });
    expect(screen.getByText("Operations gives parcels to riders.")).toBeTruthy();
  });
});

describe("what is asked of the server", () => {
  const page = (items: unknown[]) => ({ items, next_cursor: null, as_of: "2026-01-05T00:00Z" });
  const calls: string[] = [];
  const answers: Record<string, unknown> = {
    "/devices": page([
      { organisation_id: "carrier", user_id: "u1", status: "active" },
      { organisation_id: "own", user_id: "u9", status: "suspended" },
    ]),
    "/organisations/own/members": page([
      { user_id: "u1", full_name: "Ann", phone: "+254700000431", role: "rider", status: "active" },
      { user_id: "u2", full_name: "Bob", phone: null, role: "rider", status: "removed" },
      { user_id: "u3", full_name: "Cy", phone: null, role: "support", status: "active" },
    ]),
    "/organisations/carrier/members": page([
      { user_id: "u1", full_name: "Ann", phone: "+254700000431", role: "rider", status: "active" },
    ]),
    "/approvals": page([{ id: "a1", subject_id: "c1", status: "open" }]),
    "/custody-corrections/c1": { parcel_id: "p", applied_at: null },
    "/custody-exceptions": page([]),
    "/parcels/p/access-grants": page([]),
  };
  const read = vi.fn((path: string) => {
    calls.push(path);
    const answer = answers[path];
    return answer ? Promise.resolve(answer) : Promise.reject(refused(403, "missing_permission"));
  });
  const write = vi.fn();
  const shownParcel = {
    ...{ id: "p", version: 3, as_of: "2026-01-05T00:00:00Z", created_at: "2026-01-01T00:00:00Z" },
    ...{ tracking_number: "1", status: "AT_POINT", handoffs: [], recipient: {}, size: {} },
    destination: { kind: "POINT", name: "Nakuru", location: { id: "l", area: "N", hours: [] } },
    price: { currency: "KES", total: "0", lines: [] },
    ...{ pay_on_delivery: "0", pay_on_delivery_status: null, declared_value: null },
  };
  const api = {
    ...{ read, write },
    parcel: () => Promise.resolve(shownParcel),
    organisation: (id: string) => Promise.resolve({ name: id }),
  } as unknown as ApiClient;
  const adapter = (seesPlaces: boolean) =>
    holdersAdapter(api, { organisationId: "own", seesPlaces, seesCodes: true, seesProblems: true });

  test("each rider once, and only those who ride now", async () => {
    const found = await adapter(false).forCorrection("p", new AbortController().signal);
    expect(found.riders).toEqual([
      {
        id: "u1",
        name: "Ann",
        detail: expect.any(String) as string,
        phoneEnd: "431",
        canFetchCodes: true,
      },
    ]);
    expect(found.waiting).toHaveLength(2);
    expect(found.hasEveryPlace).toBe(false);
    expect(found.places.map(({ id }) => id)).toEqual(["l"]);
    expect(calls).not.toContain("/locations");
  });

  test("the word is written first and agreed to by its own id, each with its own key", async () => {
    write.mockResolvedValueOnce({ id: "c9" }).mockResolvedValueOnce({ id: "a9" });
    const { write: ask } = adapter(false);
    const word = {
      ...{ parcelId: "p", to: { kind: "RIDER", id: "u1" }, happenedAt: 0 },
      ...{ evidence: "Seen", hasAskedBuyer: false, correctsLastHandoff: true },
    };
    expect(await ask(word, "k")).toEqual({ approvalId: "a9" });
    const sent = write.mock.calls.map(([, path, key]) => `${String(path)} ${String(key)}`);
    expect(sent).toEqual(["/custody-corrections k-write", "/approvals k-ask"]);
    expect(write.mock.calls[0]?.[3]).toMatchObject({ corrects_last_handoff: true });
    expect(write.mock.calls[1]?.[3]).toMatchObject({ kind: "correct_holder", subject_id: "c9" });
  });
});

test("a place that carries the name of its area is not named twice", () => {
  const { t } = createTranslator("en");
  const place = { ...choice("n", "Nakuru Bus Park"), detail: "Nakuru" };
  expect(choiceWords(place, [], { t })).toBe("Nakuru Bus Park");
  expect(choiceWords({ ...place, detail: "Nyeri" }, [], { t })).toBe("Nakuru Bus Park, Nyeri");
});

describe("the recipient never got what we wrote that they have", () => {
  const giver = { kind: "LOCATION", id: "park" };
  const denied: Partial<HolderFacts> = {
    story: {
      ...facts.story,
      parcel: { ...parcel, status: "DELIVERED" },
      ourWord: { ...byOurWord, giver, said: "on_the_page", saidAt: 1 },
    },
  };

  test("it can only be written down as still where it was, and a colleague agrees", async () => {
    await open(denied);
    expect(screen.getByRole("heading", { name: "It is still with Bus Park, Mwendo" })).toBeTruthy();
    expect(screen.queryByLabelText(/^A rider/)).toBeNull();
    await press(button("See what will happen"));
    expect(screen.queryByRole("dialog")).toBeNull();
    fireEvent.click(screen.getByLabelText("I have seen a photo of the label"));
    type(EVIDENCE, "It is on the shelf");
    const dialog = await review();
    expect(dialog.getByText(/They get a new code and enough time/)).toBeTruthy();
    port.write.mockResolvedValue({ approvalId: "a" });
    await press(dialog.getByRole("button", { name: "Ask a colleague" }));
    expect(port.write.mock.calls[0]?.[0]).toMatchObject({
      ...{ to: giver, happenedAt: facts.asOf, hasAskedBuyer: false },
    });
    expect(onAsked).toHaveBeenCalledWith("a");
  });

  test("nothing is offered while nobody denies it, or once it was put right", async () => {
    for (const change of [{ said: null }, { isUndone: true, said: "by_calling" as const }]) {
      const word = { ...byOurWord, giver, ...change };
      await open({
        story: { ...facts.story, parcel: { ...parcel, status: "DELIVERED" }, ourWord: word },
      });
      expect(screen.queryByRole("button", { name: "See what will happen" })).toBeNull();
      cleanup();
    }
  });
});
