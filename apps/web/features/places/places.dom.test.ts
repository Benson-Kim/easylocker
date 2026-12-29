// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { isTenfold } from "../../components/staff/tenfold";
import { amountFrom, wholeFrom } from "../../components/staff/typed";
import type { ApiClient } from "../../lib/api/client";
import { button, press, refused, setScreen, type } from "../../lib/testing/page";
import { staffElement, type StaffTesting } from "../../lib/testing/staff";
import { AddPlace } from "./AddPlace";
import { placesAdapter } from "./adapter";
import { HoursPage } from "./HoursPage";
import { placeFilterFrom, positionFrom, scheduleProblems } from "./model";
import { PlacePage } from "./PlacePage";
import type { PlaceDetails, PlacesPort } from "./port";
import { TermsPage } from "./TermsPage";
import { missingIn } from "./words";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/places/p",
}));

const kes = (shillings: number) => ({ minor: shillings * 100, currency: "KES" });
const place: PlaceDetails = {
  ...({ id: "p", version: 5, name: "Nakuru", shortName: "NKR-03", kind: "point" } as const),
  ...({ status: "active", address: "A", landmark: null, area: "Nakuru" } as const),
  ...{ lastHeardAt: null, asOf: Date.now(), waitingRequestId: null, held: null },
  can: { takesPayment: false, checksId: false, prints: false, letsBuyerLook: false },
  biggest: { lengthMm: 1, widthMm: 1, heightMm: 1, weightG: 1 },
  position: { latitude: 0, longitude: 36 },
  space: { reserved: 4, here: 18, evidence: 0, most: 40 },
  schedule: { weekly: [{ weekday: 0, opens: "08:00", closes: "18:00" }], days: [] },
  terms: {
    state: "agreed",
    version: 2,
    terms: { commission: kes(15), mostParcels: 40, mostDays: 10, from: "2026-01-01" },
  },
};
const names = [
  "list",
  "load",
  "areas",
  "add",
  "setHours",
  "setTerms",
  "open",
  "askToOpen",
  "close",
  "reportFault",
  "clearFault",
] as const;
const port = Object.fromEntries(names.map((name) => [name, vi.fn()])) as {
  [Name in (typeof names)[number]]: ReturnType<typeof vi.fn<PlacesPort[Name]>>;
};

type PageOf = typeof PlacePage;
async function open(Page: PageOf, shown: PlaceDetails, options: StaffTesting = {}) {
  port.load.mockResolvedValue(shown);
  const page = createElement(Page, { port, placeId: "p" });
  render(staffElement(page, { role: "operations", ...options }));
  await screen.findByText(/As of/);
}
const dialog = async () => within(await screen.findByRole("dialog"));

beforeEach(() => {
  setScreen("wide");
  vi.resetAllMocks();
});
afterEach(cleanup);

describe("one place", () => {
  test("closing down says that it cannot be taken back, and that nothing closes on a parcel", async () => {
    await open(PlacePage, place);
    port.close.mockResolvedValue(null);
    await press(button("Close it down"));
    const asked = await dialog();
    expect(asked.getByText(/You cannot take this back/)).toBeTruthy();
    await press(asked.getByRole("button", { name: "Close it down" }));
    expect(port.close).toHaveBeenCalledExactlyOnceWith(
      { placeId: "p", version: 5 },
      expect.any(String),
    );
  });

  test("faults belong to maintenance, and closing to operations", async () => {
    await open(PlacePage, place);
    expect(screen.queryByRole("button", { name: "Report a fault" })).toBeNull();
    expect(screen.getByText(/^Only maintenance can report or clear a fault/)).toBeTruthy();
    cleanup();
    await open(PlacePage, place, { role: "maintenance" });
    expect(button("Report a fault")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Close it down" })).toBeNull();
  });

  test("a fault stops the codes and the time to collect, and the recipients hear of it", async () => {
    await open(PlacePage, place, { role: "maintenance" });
    await press(button("Report a fault"));
    const asked = await dialog();
    expect(asked.getByText(/its phones forget their codes/)).toBeTruthy();
    expect(asked.getByText(/^Time to collect stands still/)).toBeTruthy();
    expect(asked.getByText(/^Everyone whose parcel waits there gets a message/)).toBeTruthy();
    expect(asked.queryByText(/^Nobody is told/)).toBeNull();
    cleanup();
    await open(PlacePage, { ...place, status: "fault" }, { role: "maintenance" });
    await press(button("The fault is over"));
    expect((await dialog()).getByText(/gets the lost time added to the last day/)).toBeTruthy();
  });

  test("a place without its records leads to a second person, with what is missing said", async () => {
    await open(PlacePage, { ...place, status: "planned" });
    port.open.mockRejectedValue(
      refused(409, "location_not_ready", {
        message: "Still missing: active contract, current compliance records.",
      }),
    );
    port.askToOpen.mockResolvedValue({ requestId: "r" });
    await press(button("Open this place"));
    const asked = await dialog();
    await press(asked.getByRole("button", { name: "Open this place" }));
    expect(asked.getByText("Missing: a signed contract, valid licences and permits.")).toBeTruthy();
    await press(asked.getByRole("button", { name: "Ask a second person" }));
    type("Which papers did you see, and where are they?", "Both, in the folder.");
    const second = screen.getAllByRole("button", { name: "Ask a second person" }).at(-1);
    if (!second) throw new Error("The second question is open");
    await press(second);
    expect(port.askToOpen).toHaveBeenCalledWith(
      { placeId: "p", version: 5, reason: "Both, in the folder." },
      expect.any(String),
    );
    expect(await screen.findByText("A request to open it waits")).toBeTruthy();
  });

  test("a place without hours or terms is not offered for opening", async () => {
    await open(PlacePage, {
      ...place,
      status: "planned",
      schedule: { weekly: [], days: [] },
      terms: { state: "none" },
    });
    expect(screen.queryByRole("button", { name: "Open this place" })).toBeNull();
    expect(screen.getAllByText("Still to do")).toHaveLength(2);
  });
});

describe("opening hours", () => {
  test("a colleague’s newer hours stand beside what was typed, and are replaced only knowingly", async () => {
    await open(HoursPage, place);
    fireEvent.change(screen.getByLabelText("Monday: closes"), { target: { value: "17:00" } });
    await press(button("See what will happen"));
    const asked = await dialog();
    port.setHours.mockRejectedValueOnce(refused(409, "stale_version"));
    const theirs = { weekly: [{ weekday: 0, opens: "10:00", closes: "14:00" }], days: [] };
    port.load.mockResolvedValue({ ...place, version: 6, schedule: theirs });
    await press(asked.getByRole("button", { name: "Save the hours" }));
    expect(await screen.findByText("This changed while you were reading")).toBeTruthy();
    expect(await screen.findByText("10:00–14:00")).toBeTruthy();
    expect(screen.getByLabelText<HTMLInputElement>("Monday: closes").value).toBe("17:00");

    port.setHours.mockResolvedValue(null);
    await press(button("See what will happen"));
    await press((await dialog()).getByRole("button", { name: "Save the hours" }));
    expect(port.setHours.mock.calls.at(-1)?.[0].version).toBe(6);
  });

  test("hours that cannot be right are not sent", async () => {
    await open(HoursPage, place);
    fireEvent.change(screen.getByLabelText("Monday: closes"), { target: { value: "07:00" } });
    await press(button("See what will happen"));
    expect(screen.getByText(/^It has to close after it opens/)).toBeTruthy();
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  test.each([
    [[{ opens: "08:00", closes: "00:00" }], undefined],
    [[{ opens: "18:00", closes: "02:00" }], "backwards"],
    [[{ opens: "08:00", closes: "" }], "empty"],
    [
      [
        { opens: "13:00", closes: "18:00" },
        { opens: "08:00", closes: "13:30" },
      ],
      "overlap",
    ],
    [
      [
        { opens: "13:00", closes: "18:00" },
        { opens: "08:00", closes: "13:00" },
      ],
      undefined,
    ],
  ])("%j", (hours, wanted) => {
    const weekly = hours.map((one) => ({ weekday: 2, ...one }));
    expect(scheduleProblems({ weekly, days: [] }).week.get(2)).toBe(wanted);
  });

  test("a date is needed, and once only", () => {
    const days = ["2027-01-01", "", "2027-01-01"].map((date) => ({ date, hours: null }));
    expect([...scheduleProblems({ weekly: [], days }).dates]).toEqual([
      [1, "noDate"],
      [2, "twice"],
    ]);
  });
});

describe("terms", () => {
  test("ten times the amount has to be typed again, and pasting does not count", async () => {
    await open(TermsPage, place);
    type("Paid to the place for each parcel, in KES", "150");
    expect(screen.getByText("This is ten times the value now, or more")).toBeTruthy();
    await press(button("See what will happen"));
    expect(screen.queryByRole("dialog")).toBeNull();
    const again = screen.getByLabelText(/^If KES.150 is right, type it again$/);
    expect(fireEvent.paste(again)).toBe(false);
    fireEvent.change(again, { target: { value: "150" } });
    await press(button("See what will happen"));
    port.setTerms.mockResolvedValue(null);
    await press((await dialog()).getByRole("button", { name: "Save the terms" }));
    expect(port.setTerms.mock.calls[0]?.[0]).toMatchObject({
      version: 2,
      terms: { commission: kes(150), mostParcels: 40 },
    });
  });

  test("terms in force cannot be replaced by later ones", async () => {
    await open(TermsPage, place);
    type("Count from", "2099-01-01");
    await press(button("See what will happen"));
    expect(screen.getByText(/^They replace the old ones at once/)).toBeTruthy();
    expect(screen.queryByRole("dialog")).toBeNull();
  });
});

test("a new place names its owner, and nothing is sent from a half filled form", async () => {
  port.areas.mockResolvedValue([{ name: "Nyeri", town: "Nyeri" }]);
  const page = createElement(AddPlace, { port, owner: "Mfano", onAdded: vi.fn() });
  render(staffElement(page, { role: "operations" }));
  expect(await screen.findByText(/^It will belong to Mfano, for good/)).toBeTruthy();
  await press(button("See what will happen"));
  expect(screen.getAllByText("This is needed.").length).toBeGreaterThan(2);
  expect(screen.queryByRole("dialog")).toBeNull();
  expect(port.add).not.toHaveBeenCalled();
});

describe("what people type", () => {
  test.each([
    ["-0.4197, 36.9553", { latitude: -0.4197, longitude: 36.9553 }],
    ["36.9553, -0.4197", null],
    ["51.5, -0.12", null],
    ["Nyeri", null],
  ])("the position %s", (text, wanted) => {
    expect(positionFrom(text)).toEqual(wanted);
  });

  test.each([
    ["15", 1_500],
    ["12.50", 1_250],
    ["1,500", 150_000],
    ["1,5", null],
    ["-3", null],
    ["1e3", null],
  ])("the amount %s", (text, wanted) => {
    expect(amountFrom(text)?.minor ?? null).toBe(wanted);
  });

  test("whole numbers stay inside their limits", () => {
    expect([wholeFrom("90", 1, 90), wholeFrom("91", 1, 90), wholeFrom("4.5", 1, 90)]).toEqual([
      90,
      null,
      null,
    ]);
  });

  test("only a value ten times off is unlikely, and only beside one before", () => {
    expect([
      isTenfold(15, 150),
      isTenfold(15, 149),
      isTenfold(150, 15),
      isTenfold(null, 9),
    ]).toEqual([true, false, true, false]);
  });
});

test("terms that were never agreed are told apart from terms that could not be read", async () => {
  const answers = (status: number) => ({
    read: (path: string) => {
      if (path.endsWith("/terms")) return Promise.reject(refused(status, "x"));
      if (/\/locations\/p$/.test(path)) {
        return Promise.resolve({
          ...{ id: "p", version: 1, name: "N", location_code: "N", kind: "hub", status: "active" },
          ...{ address: "A", landmark: null, area: "A", last_contact_at: null, position: {} },
          ...{ as_of: "2026-12-24T08:00:00Z", capabilities: {}, max_parcel: {} },
        });
      }
      return Promise.reject(refused(503, "x"));
    },
  });
  const termsOf = async (status: number) => {
    const api = answers(status) as unknown as ApiClient;
    const reader = { seesRequests: false };
    return (await placesAdapter(api, reader).load("p", new AbortController().signal)).terms;
  };
  expect(await termsOf(404)).toEqual({ state: "none" });
  expect(await termsOf(503)).toBeNull();
});

test("the server’s sentence is read for what is missing", () => {
  expect(missingIn("This location is not ready. Still missing: opening hours.")).toEqual([
    "opening hours",
  ]);
  expect(placeFilterFrom({ show: "fault", kind: "x" })).toEqual({ status: "fault", kind: null });
});
