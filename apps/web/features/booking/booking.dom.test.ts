// @vitest-environment happy-dom
import type { ProblemCode } from "../../lib/api/problem";
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { createElement, useState } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import {
  button,
  field,
  lost,
  NOW,
  pageElement,
  press,
  refused,
  setScreen,
  showPage,
  type,
  unheardOf,
} from "../../lib/testing/page";
import { Booking } from "./Booking";
import { type Draft, newDraft } from "./drafts";
import { deviceDrafts } from "./draftStorage";
import { emptyForm, type Step } from "./model";
import {
  collection,
  doorForm,
  fakeBookingPort,
  fakeStorage,
  place,
  quoteOf,
  receipt,
  saved,
} from "./testing";
import { useOutbox } from "./useOutbox";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

const owner = { personId: "p", organisationId: "o" };
let storage = fakeStorage();
let store = deviceDrafts(
  () => storage,
  window,
  () => Date.now(),
);
let port = fakeBookingPort();
const onSessionLost = vi.fn();
const collectionArea = { read: () => "", write: vi.fn() };

let canSetCollection = true;
let made = 0;
const draftOf = (form = doorForm): Draft =>
  newDraft(() => `draft-key-${(made += 1)}`, Date.now(), form);

interface PageProps {
  tillHref?: string | null;
  initial: Draft | null;
  online?: boolean;
  startsAt?: Step;
}

function Page({ initial, online = true, startsAt, tillHref = "/organisation/till" }: PageProps) {
  const outbox = useOutbox({ store, book: port.book, owner, online });
  const [round, setRound] = useState(0);
  return createElement(Booking, {
    key: round,
    port,
    outbox,
    online,
    initial: round === 0 ? initial : null,
    collectionArea,
    onSessionLost,
    access: { canPick: true, canSave: true, canSetCollection, tillHref },
    onAnother: () => setRound(round + 1),
    onDiscarded: vi.fn(),
    ...(startsAt ? { startsAt } : {}),
  });
}
const pageOf = (initial: Draft | null, online = true) => createElement(Page, { initial, online });
const open = (initial: Draft | null = draftOf(), online = true) =>
  showPage(pageOf(initial, online));
const kept = () => store.list(owner);

async function toReview() {
  await screen.findByRole("radio", { name: /Next day/ });
  await press(button("Check the booking"));
  await screen.findByRole("heading", { name: "Check and confirm" });
}

beforeEach(() => {
  vi.clearAllMocks();
  storage = fakeStorage();
  store = deviceDrafts(
    () => storage,
    window,
    () => Date.now(),
  );
  port = fakeBookingPort();
  setScreen("wide");
  canSetCollection = true;
});
afterEach(cleanup);

describe("the page that says what happened", () => {
  let now = NOW;
  const openTimed = (online: boolean) =>
    render(pageElement(pageOf(draftOf(), online), "en", () => now));
  /** What the second press of a double press lands on, once the first has changed the page. */
  const second = async (name: string) => press(await screen.findByRole("button", { name }));

  test.each([
    [true, "Confirm booking", "The parcel is booked"],
    [false, "Save on this device", "Not booked: saved on this device only"],
  ])("online %s: it is at the top, said aloud and not skipped", async (online, name, title) => {
    const scrollTo = vi.spyOn(window, "scrollTo");
    openTimed(online);
    if (online) await screen.findByRole("radio", { name: /Next day/ });
    await press(button("Check the booking"));
    scrollTo.mockClear();
    await press(button(name));
    await second("Book another");
    expect(document.activeElement).toBe(screen.getByRole("heading", { level: 1, name: title }));
    expect(scrollTo).toHaveBeenCalledWith(0, 0);
    now += 999;
    await second("Book another");
    expect(screen.getByRole("heading", { level: 1, name: title })).toBeTruthy();
    now += 1;
    await second("Book another");
    expect(screen.queryByRole("heading", { level: 1, name: title })).toBeNull();
    expect(port.book).toHaveBeenCalledTimes(online ? 1 : 0);
  });

  test("a clock that was set back does not lock the buttons", async () => {
    openTimed(false);
    await press(button("Check the booking"));
    await press(button("Save on this device"));
    now -= 3_600_000;
    await second("Book another");
    expect(screen.queryByText("Not booked: saved on this device only")).toBeNull();
  });
});

describe("how big and how heavy", () => {
  const unmeasured = { lengthCm: "", widthCm: "", heightCm: "", weightKg: "" };
  const picked = { ...unmeasured, sizePreset: "large" as const, weightBand: 5 };
  const openParcel = (form = emptyForm) => {
    setScreen("phone");
    return showPage(createElement(Page, { initial: draftOf(form), startsAt: "parcel" }));
  };
  const radio = (name: RegExp) => screen.getByRole<HTMLInputElement>("radio", { name });
  const exact = () => button("I know the exact size").getAttribute("aria-expanded");

  test("both are asked, nothing is chosen, and the weight is never filled in", async () => {
    openParcel();
    expect(screen.getAllByRole<HTMLInputElement>("radio").some(({ checked }) => checked)).toBe(
      false,
    );
    expect(exact()).toBe("false");
    await press(radio(/^Medium.*One shoe box/));
    await press(button(/^Next:/));
    expect(screen.getByText("Say how heavy it is.")).toBeTruthy();
    expect(screen.queryByText("Choose a size.")).toBeNull();
    expect(exact()).toBe("false");
    await waitFor(() => expect(document.activeElement).toBe(radio(/^Up to 2 kg/)));
    await press(radio(/^Up to 5 kg/));
    expect(screen.queryByText("Say how heavy it is.")).toBeNull();
    expect(field("Weight, kg").value).toBe("");
    expect(screen.getByText("We use the size you picked: Medium.")).toBeTruthy();
    expect(screen.getByText("We use the weight you picked: up to 5 kg.")).toBeTruthy();
  });

  test("typing wins over picking, says so, and gives way again when it is cleared", async () => {
    setScreen("wide");
    open(draftOf({ ...emptyForm, sizePreset: "medium", weightBand: 5 }));
    const typed = ["Length, cm", "Width, cm", "Height, cm", "Weight, kg"];
    expect(typed.map((name) => field(name).value)).toEqual(["", "", "", ""]);
    type("Length, cm", "40");
    expect(screen.getByText("Type all three sides, or clear them to use Medium.")).toBeTruthy();
    type("Width, cm", "30");
    type("Height, cm", "20");
    expect(screen.getByText("We use the size you typed: 40 × 30 × 20 cm.")).toBeTruthy();
    expect(radio(/^Medium/).checked).toBe(false);
    expect(screen.getByText("We use the weight you picked: up to 5 kg.")).toBeTruthy();
    for (const name of typed.slice(0, 3)) type(name, "");
    expect(radio(/^Medium/).checked).toBe(true);
    type("Weight, kg", "2.5");
    expect(screen.getByText("We use the weight you typed: 2.5 kg.")).toBeTruthy();
    await press(radio(/^Up to 10 kg/));
    expect(field("Weight, kg").value).toBe("");
    await screen.findByText("Westlands, Shop 4");
  });

  test("the question about weight is short, with how to answer it below", () => {
    openParcel();
    const group = screen.getByRole("radiogroup", { name: "How heavy is it?" });
    const about = group.getAttribute("aria-describedby")?.split(" ") ?? [];
    expect(document.getElementById(about[0] ?? "")?.textContent).toBe(
      "Between two? Pick the heavier one.",
    );
  });

  test("a mistake has a sign beside its words, not only a colour", async () => {
    openParcel();
    await press(button(/^Next:/));
    const mistakes = screen.getAllByRole("alert").filter(({ tagName }) => tagName === "P");
    expect(mistakes.length).toBeGreaterThan(3);
    for (const one of mistakes) expect(one.querySelector("[aria-hidden] svg")).toBeTruthy();
  });

  test("a band is sent as its top and always said as the most it can be", async () => {
    showPage(
      createElement(Page, {
        initial: draftOf({ ...doorForm, ...picked }),
        startsAt: "review",
      }),
    );
    expect(screen.getByText("Up to 5 kg")).toBeTruthy();
    expect(screen.queryByText("5 kg")).toBeNull();
    expect(screen.getByText("Up to 55 × 35 × 35 cm")).toBeTruthy();
    await waitFor(() => expect(button("Confirm booking")).toHaveProperty("disabled", false));
    await press(button("Confirm booking"));
    expect(port.book.mock.calls[0]?.[0].size).toMatchObject({ weightG: 5_000, heightMm: 350 });
    cleanup();
    openParcel({ ...doorForm, ...picked });
    expect([radio(/^Large/).checked, radio(/^Up to 5 kg/).checked]).toEqual([true, true]);
  });

  test("values of their own stay as typed, in fields that are open", () => {
    openParcel({ ...doorForm, weightKg: "2.5" });
    expect(exact()).toBe("true");
    expect(field("Weight, kg").value).toBe("2.5");
    expect(screen.getAllByRole<HTMLInputElement>("radio").some(({ checked }) => checked)).toBe(
      false,
    );
    cleanup();
    setScreen("wide");
    open(draftOf(emptyForm));
    expect(exact()).toBe("true");
  });

  test("too heavy, and too big for a locker, say what to do instead", async () => {
    openParcel({ ...doorForm, weightKg: "16" });
    await press(button(/^Next:/));
    expect(
      screen.getByText("We carry parcels up to 15 kg. Split it into two parcels."),
    ).toBeTruthy();
    cleanup();
    setScreen("wide");
    port.places.mockResolvedValue({
      asOf: Date.now(),
      items: [place("b", "small")],
      nextCursor: null,
    });
    open(draftOf({ ...doorForm, kind: "LOCKER" }));
    expect(
      await screen.findByText(
        "This is too big for a locker. Choose a pickup point or delivery to the door.",
      ),
    ).toBeTruthy();
  });
});

describe("the browser's own Back and Forward", () => {
  const go = async (delta: number) => {
    await act(async () => {
      window.history.go(delta);
      await new Promise((resolve) => setTimeout(resolve, 10));
    });
  };
  const at = () => screen.getByRole("heading", { level: 1 }).textContent;
  const next = () => press(button(/^Next:/));

  test("move one step at a time on a phone, and lose nothing", async () => {
    setScreen("phone");
    const before = window.history.length;
    open();
    await next();
    await next();
    expect(at()).toBe("Where it goes");
    expect(window.history.length).toBe(before + 2);
    await go(-1);
    expect(at()).toBe("The parcel");
    await waitFor(() =>
      expect(document.activeElement).toBe(screen.getByRole("heading", { level: 1 })),
    );
    await go(-1);
    expect(at()).toBe("Who gets it");
    await go(2);
    expect(at()).toBe("Where it goes");
    await press(button("The parcel"));
    await go(0);
    await go(-1);
    expect(at()).toBe("Who gets it");
    expect(field("Recipient’s name").value).toBe(doorForm.name);
  });

  test.each([
    ["Address", { address: `Kapsoya, ${"past the church, ".repeat(40)}green gate` }, 500],
    ["What is inside", { contents: `${"2 dresses, ".repeat(30)}belt` }, 200],
  ])("keep every word that was pasted into %s, and wait until it fits", async (_, form, most) => {
    const [name, value = ""] = Object.entries(form)[0] ?? [];
    open(draftOf({ ...doorForm, ...form }));
    const box = screen.getByDisplayValue(value);
    expect(box.getAttribute("maxlength")).toBeNull();
    expect(screen.getByText(`Keep this to ${most} characters. Shorten it to go on.`)).toBeTruthy();
    const more = value.trim().length - most;
    expect(screen.getByText(`${more} characters too many`)).toBeTruthy();
    await screen.findByRole("radio", { name: /Next day/ });
    await press(button("Check the booking"));
    expect(screen.queryByRole("heading", { name: "Check and confirm" })).toBeNull();
    expect(box.getAttribute("aria-invalid"), name).toBe("true");
    fireEvent.change(box, { target: { value: "Short enough now" } });
    expect(screen.queryByText(/too many/)).toBeNull();
    await toReview();
  });

  test("name the goods to the buyer unless the seller ticks not to", async () => {
    open();
    const tick = screen.getByRole<HTMLInputElement>("checkbox", { name: "Do not name the goods" });
    expect(tick.checked).toBe(false);
    expect(screen.queryByText(/Our support can still see it/)).toBeNull();
    await press(tick);
    expect(screen.getByText(/Our support can still see it/)).toBeTruthy();
    await toReview();
    expect(screen.getByText("Only once they show that they have the phone")).toBeTruthy();
    await press(button("Confirm booking"));
    await waitFor(() => expect(port.book).toHaveBeenCalled());
    expect(port.book.mock.calls[0]?.[0].isDiscreet).toBe(true);
  });

  test("warn while a phone number is typed into an address, and still go on", async () => {
    open(draftOf(doorForm));
    const warned = () => screen.queryAllByText(/There is a phone number in this/).length;
    expect(warned()).toBe(0);
    const box = field("Address");
    fireEvent.change(box, { target: { value: "Blue gate, call 0712 000 41" } });
    expect(warned()).toBe(0);
    fireEvent.change(box, { target: { value: "Blue gate, call 0712 000 419" } });
    expect(warned()).toBe(1);
    expect(box.getAttribute("aria-invalid")).toBeNull();
    expect(box.getAttribute("aria-describedby")).toContain("warning");
    await toReview();
  });

  test("lead from the review back to the form on a wide screen", async () => {
    open();
    await toReview();
    await go(-1);
    expect(at()).toBe("Book a parcel");
    await go(1);
    expect(at()).toBe("Check and confirm");
  });

  test("leave the page once the parcel is booked, and never open the form again", async () => {
    window.history.pushState({ page: "before" }, "");
    window.history.pushState({ page: "booking" }, "");
    open();
    await toReview();
    await press(button("Confirm booking"));
    await screen.findByText("The parcel is booked");
    await go(0);
    expect(window.history.state).toMatchObject({ page: "booking" });
    await go(-1);
    expect(window.history.state).toEqual({ page: "before" });
    expect(screen.queryByRole("button", { name: "Confirm booking" })).toBeNull();
  });

  test("keep what the router stored with each entry", async () => {
    window.history.pushState({ router: "tree" }, "");
    open();
    await toReview();
    expect(window.history.state).toMatchObject({ router: "tree" });
  });
});

describe("work that is not finished", () => {
  const leaves = () => {
    const event = new Event("beforeunload", { cancelable: true });
    window.dispatchEvent(event);
    return event.defaultPrevented ? "warned" : "quiet";
  };

  test("is kept as it is typed, with its step and its key, and is no draft", async () => {
    setScreen("phone");
    open(null);
    expect(store.unfinished(owner)).toBeNull();
    type("Recipient’s name", "Achieng");
    const first = store.unfinished(owner);
    expect(first).toMatchObject({ step: "recipient", draft: { form: { name: "Achieng" } } });
    type("Recipient’s phone number", "0712 000 111");
    type("Phone number again", "0712 000 111");
    await press(button(/^Next:/));
    expect(store.unfinished(owner)).toMatchObject({
      step: "parcel",
      draft: { key: first?.draft.key, attempt: null },
    });
    expect(kept()).toEqual([]);
    expect(leaves()).toBe("quiet");
  });

  test("a stored draft that was only opened is not unfinished work", async () => {
    store.save(owner, draftOf());
    open(kept()[0] ?? null);
    await screen.findByRole("radio", { name: /Next day/ });
    expect(store.unfinished(owner)).toBeNull();
    type("Recipient’s name", "Changed");
    expect(store.unfinished(owner)?.draft.form.name).toBe("Changed");
    expect(kept()[0]?.form.name).toBe(doorForm.name);
  });

  test("a browser that refuses to keep it warns before the page is left", () => {
    store = deviceDrafts(
      () => {
        throw new DOMException("full", "QuotaExceededError");
      },
      window,
      () => Date.now(),
    );
    open(null);
    expect(leaves()).toBe("quiet");
    type("Recipient’s name", "Achieng");
    expect(leaves()).toBe("warned");
  });

  test("while there is no answer it stays, so that the page opens on the attempt again", async () => {
    port.book.mockRejectedValue(lost());
    open();
    await toReview();
    await press(button("Confirm booking"));
    await screen.findByText("We do not know yet if this was booked");
    expect(store.unfinished(owner)?.draft.id).toBe(kept()[0]?.id);
  });
});

describe("booking a parcel", () => {
  test("goes from the form through a review to a tracking number", async () => {
    open();
    await toReview();
    expect(screen.getByText("Achieng Odhiambo")).toBeTruthy();
    expect(screen.getAllByText(/KES.250/).length).toBeGreaterThan(0);
    expect(port.book).not.toHaveBeenCalled();
    await press(button("Confirm booking"));
    expect(await screen.findByText(/4821.7093.55128/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Open the parcel" }).getAttribute("href")).toBe(
      "/parcels/p1",
    );
    expect(port.book).toHaveBeenCalledTimes(1);
    expect(port.book.mock.calls[0]?.[0]).toMatchObject({
      quote: { quoteId: "q1", optionId: "o1" },
      destination: { kind: "DOOR", id: "address-1" },
      payOnDelivery: "0",
    });
    expect(kept()).toEqual([]);
    expect(collectionArea.write).toHaveBeenCalledWith("Westlands");
    expect(store.unfinished(owner)).toBeNull();
  });

  test("on a phone it is one step at a time, and stops at what is missing", async () => {
    setScreen("phone");
    open(draftOf(emptyForm));
    expect(screen.getByText("Step 1 of 6")).toBeTruthy();
    await press(button(/^Next:/));
    expect(screen.getByText("Type the recipient’s name.")).toBeTruthy();
    await waitFor(() => expect(document.activeElement).toBe(field("Recipient’s name")));
    type("Recipient’s name", "Achieng");
    type("Recipient’s phone number", "0712 000 111");
    type("Phone number again", "0712 000 112");
    await press(button(/^Next:/));
    expect(screen.getByText("The two phone numbers are not the same.")).toBeTruthy();
    type("Phone number again", "0712 000 111");
    await press(button(/^Next:/));
    expect(screen.getByText("Step 2 of 6")).toBeTruthy();
    await press(screen.getByRole("radio", { name: /^Small/ }));
    expect(field("Length, cm").value).toBe("");
    expect(field("Weight, kg").value).toBe("");
    await press(button("Who gets it"));
    expect(field("Recipient’s name").value).toBe("Achieng");
  });

  test("a place the parcel does not fit cannot be chosen, and says why below the others", async () => {
    open(draftOf({ ...doorForm, kind: "POINT" }));
    await screen.findByRole("radio", { name: /Place a/ });
    expect(screen.queryByRole("radio", { name: /Place b/ })).toBeNull();
    const folded = button("1 place cannot take this parcel");
    expect(folded.getAttribute("aria-expanded")).toBe("false");
    await press(folded);
    expect(folded.getAttribute("aria-expanded")).toBe("true");
    expect(
      screen.getByText(/The parcel is too big for this place\..*10 × 10 × 10 cm/),
    ).toBeTruthy();
    await press(screen.getByRole("radio", { name: /Place a/ }));
    expect(screen.getByText("Chosen: Place a")).toBeTruthy();
    await waitFor(() =>
      expect(port.quote.mock.calls.at(-1)?.[0]).toMatchObject({ to: { placeId: "a" } }),
    );
  });

  test("a size changed after choosing a place is caught before the review", async () => {
    const form = { ...doorForm, kind: "POINT" as const, place: place("a"), lengthCm: "90" };
    open(draftOf(form));
    await press(button("Check the booking"));
    expect(screen.getAllByText("The parcel is too big for this place.").length).toBeGreaterThan(0);
    expect(screen.queryByText("Is everything right?")).toBeNull();
  });

  test("a locker takes no pay on delivery, says so first, and never drops an amount in silence", async () => {
    open(draftOf({ ...doorForm, payOnDelivery: "500" }));
    expect(screen.getByText(/A locker cannot take payment/)).toBeTruthy();
    expect(screen.queryByText(/will be removed/)).toBeNull();
    await press(screen.getByRole("radio", { name: "Locker" }));
    expect(screen.getAllByText(/^The amount to collect, KES.500, will be removed$/)).toHaveLength(
      2,
    );
    expect(screen.queryByLabelText("Amount the recipient pays you, if any")).toBeNull();
    await press(await screen.findByRole("radio", { name: /Place a/ }));
    await press(await screen.findByRole("radio", { name: /Next day/ }));
    await toReview();
    expect(screen.getByText(/^KES.500 removed\. A locker cannot take payment\.$/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Change pay on delivery" })).toBeNull();
    await press(button("Confirm booking"));
    expect(port.book.mock.calls[0]?.[0]).toMatchObject({ payOnDelivery: "0" });
  });

  test("the amount comes back when it is not a locker after all", async () => {
    open(draftOf({ ...doorForm, payOnDelivery: "500" }));
    await press(screen.getByRole("radio", { name: "Locker" }));
    await press(screen.getByRole("radio", { name: "Door" }));
    expect(field("Amount the recipient pays you, if any").value).toBe("500");
    expect(screen.queryByText(/will be removed/)).toBeNull();
  });

  test("the steps are counted without the one a locker does not have", async () => {
    setScreen("phone");
    showPage(
      createElement(Page, {
        initial: draftOf({ ...doorForm, kind: "LOCKER", place: place("a") }),
        startsAt: "service",
      }),
    );
    expect(screen.getByText("Step 4 of 5")).toBeTruthy();
    await screen.findByRole("radio", { name: /Next day/ });
    await press(button("Next: check and confirm"));
    expect(screen.getByText("Step 5 of 5")).toBeTruthy();
    cleanup();
    showPage(createElement(Page, { initial: draftOf(), startsAt: "service" }));
    expect(screen.getByText("Step 4 of 6")).toBeTruthy();
  });

  test("a part of an area's name is enough, and two that fit are asked about", async () => {
    port.areas.mockResolvedValue(["Westlands", "West Pokot", "Thika"]);
    open(draftOf({ ...doorForm, kind: "POINT" }));
    await screen.findByRole("radio", { name: /Place a/ });
    const search = () => port.places.mock.calls.at(-1)?.[0].area;
    type("Area", "thi");
    await press(button("Find places"));
    expect(search()).toBe("Thika");
    type("Area", "west");
    await press(button("Find places"));
    expect(screen.getByText("Which area do you mean?")).toBeTruthy();
    expect(search()).toBe("Thika");
    await press(button("West Pokot"));
    expect(search()).toBe("West Pokot");
    expect(screen.queryByText("Which area do you mean?")).toBeNull();
  });

  test("the price is in view as soon as it is known, and stays there", async () => {
    setScreen("phone");
    open(draftOf({ ...doorForm, service: null }));
    expect(await screen.findByText(/^From KES.250$/)).toBeTruthy();
    cleanup();
    open(draftOf());
    await waitFor(() => expect(screen.getByText("Total").nextSibling?.textContent).toMatch(/250/));
    cleanup();
    open(draftOf(emptyForm));
    expect(screen.queryByText("Total")).toBeNull();
  });

  test("Enter in a field goes on, and in a search of its own it does not", async () => {
    setScreen("phone");
    open(draftOf({ ...doorForm, kind: "POINT", place: null }));
    const enter = (name: string) =>
      act(async () => void fireEvent.keyDown(field(name), { key: "Enter" }));
    await enter("Recipient’s name");
    expect(screen.getByText("Step 2 of 6")).toBeTruthy();
    await enter("What is inside?");
    expect(screen.getByText("Step 3 of 6")).toBeTruthy();
    await enter("Area");
    expect(screen.getByText("Step 3 of 6")).toBeTruthy();
    expect(screen.queryByText("Choose a place.")).toBeNull();
  });

  test("a failed part of the page gives the reference to read out", async () => {
    port.quote.mockRejectedValue(refused(422, unheardOf("x"), { reference: "E7K4MQ29" }));
    port.places.mockRejectedValue(refused(422, unheardOf("x"), { reference: "A2B3C4D5" }));
    open(draftOf({ ...doorForm, kind: "POINT", place: place("a") }));
    expect(await screen.findByText(/Reference E7K4.MQ29/)).toBeTruthy();
    expect(await screen.findByText(/Reference A2B3.C4D5/)).toBeTruthy();
  });

  test("a service without a price says why", async () => {
    open();
    expect(await screen.findByText(/Same day: Not offered on this route yet/)).toBeTruthy();
  });

  test("a price that could not be loaded can be asked for again", async () => {
    port.quote.mockRejectedValue(lost());
    open();
    expect(await screen.findByText("We could not get the price.")).toBeTruthy();
    port.quote.mockResolvedValue(quoteOf());
    await press(button("Try again"));
    expect(await screen.findByRole("radio", { name: /Next day/ })).toBeTruthy();
  });
});

describe("what a seller must say and set first", () => {
  const goods = (name: string) => screen.getByRole<HTMLInputElement>("checkbox", { name });

  test("goods we do not carry stop the booking before anything is sent", async () => {
    open(draftOf({ ...doorForm, refusedGoods: null }));
    await screen.findByRole("checkbox", { name: "Cash" });
    await press(button("Check the booking"));
    expect(screen.getByText("Answer this to go on.")).toBeTruthy();
    await press(goods("Medicines"));
    expect(screen.getByText(/We do not carry this: Medicines/)).toBeTruthy();
    await press(button("Check the booking"));
    expect(screen.queryByText("Is everything right?")).toBeNull();
    await press(goods("Medicines"));
    expect(goods("None of these").checked).toBe(false);
    await press(goods("None of these"));
    await toReview();
    expect(screen.getByText("Goods we do not carry")).toBeTruthy();
    await press(button("Confirm booking"));
    expect(port.book.mock.calls[0]?.[0]).toMatchObject({
      declaredValue: "3000",
      refusedGoods: { listVersion: 1, contains: [] },
      dropOffId: null,
    });
  });

  test("an answer to an older list has to be given again", async () => {
    port.refusedGoods.mockResolvedValue({ version: 2, categories: ["CASH"] });
    open();
    await screen.findByRole("checkbox", { name: "Cash" });
    expect(goods("None of these").checked).toBe(false);
    await press(button("Check the booking"));
    expect(screen.getByText("Answer this to go on.")).toBeTruthy();
  });

  test("the price starts at the collection address, whatever the draft remembered", async () => {
    port.collectionAddress.mockResolvedValue({ ...collection, area: "Nairobi CBD" });
    open();
    await toReview();
    expect(port.quote.mock.calls.at(-1)?.[0]).toMatchObject({ fromArea: "Nairobi CBD" });
  });

  test("an administrator sets a missing collection address on the spot", async () => {
    port.collectionAddress.mockResolvedValue(null);
    open();
    const set = await screen.findByRole("button", { name: "Set the collection address" });
    await press(button("Check the booking"));
    await waitFor(() => expect(document.activeElement).toBe(set));
    await press(set);
    type("Area we collect from", "Atlantis");
    type("Address we collect from", "Shop 4");
    await press(button("Save for all parcels"));
    expect(screen.getByText(/We do not serve that area/)).toBeTruthy();
    expect(port.setCollectionAddress).not.toHaveBeenCalled();
    type("Area we collect from", "westlands");
    port.collectionAddress.mockResolvedValue(collection);
    await press(button("Save for all parcels"));
    expect(port.setCollectionAddress).toHaveBeenCalledWith(
      { version: 0, area: "Westlands", text: "Shop 4", landmark: null },
      expect.any(String),
    );
    expect(await screen.findByText("Westlands, Shop 4")).toBeTruthy();
  });

  test("a colleague's newer collection address is shown before it is replaced", async () => {
    port.setCollectionAddress.mockRejectedValueOnce(refused(409, "stale_version"));
    open();
    await press(await screen.findByRole("button", { name: "Change the collection address" }));
    port.collectionAddress.mockResolvedValue({ ...collection, version: 3, text: "Shop 9" });
    await press(button("Save for all parcels"));
    expect(await screen.findByText("Westlands, Shop 9")).toBeTruthy();
    expect(field("Address we collect from").value).toBe("Shop 4");
    await press(button("Save for all parcels"));
    expect(port.setCollectionAddress.mock.calls[1]?.[0]).toMatchObject({ version: 3 });
  });

  test("after a lost answer the same collection address is asked about again", async () => {
    port.setCollectionAddress.mockRejectedValueOnce(lost());
    open();
    await press(await screen.findByRole("button", { name: "Change the collection address" }));
    type("Address we collect from", "Shop 5");
    await press(button("Save for all parcels"));
    expect(await screen.findByText("We do not know if this was saved")).toBeTruthy();
    expect(screen.queryByText(/We could not save this address/)).toBeNull();
    expect(field("Address we collect from").disabled).toBe(true);
    await press(button("Check again"));
    const [first, second] = port.setCollectionAddress.mock.calls;
    expect(second).toEqual(first);
  });

  test("someone who may not set it is told whom to ask", async () => {
    canSetCollection = false;
    port.collectionAddress.mockResolvedValue(null);
    open();
    expect(await screen.findByText(/Ask an administrator of your organisation/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Set the collection address" })).toBeNull();
  });

  test("an area we do not serve is caught without asking for a price", async () => {
    open(draftOf({ ...doorForm, toArea: "Atlantis" }));
    await screen.findByText("Westlands, Shop 4");
    await press(button("Check the booking"));
    expect(screen.getByText(/We do not serve that area/)).toBeTruthy();
  });

  test("no route is explained with both areas", async () => {
    port.quote.mockResolvedValue({
      ...quoteOf(),
      options: [],
      missing: [{ service: null, reason: "no_route" }],
    });
    open();
    expect(await screen.findByText(/We have no route from Westlands to Thika yet/)).toBeTruthy();
  });

  test("a parcel can be taken to a point, and then says so after booking", async () => {
    port.book.mockResolvedValueOnce({
      parcelId: "p1",
      trackingNumber: "4821709355128",
      total: { minor: 1, currency: "KES" },
      status: "BOOKED",
      needsContentsCheck: true,
    });
    open();
    await press(screen.getByRole("radio", { name: /You take it to a pickup point/ }));
    await press(button("Check the booking"));
    expect(screen.getByText("Choose the point you take it to.")).toBeTruthy();
    await press(await screen.findByRole("radio", { name: /Place b/ }));
    await toReview();
    expect(screen.getByText("You take it to Place b, Thika")).toBeTruthy();
    await press(button("Confirm booking"));
    expect(port.book.mock.calls[0]?.[0]).toMatchObject({ dropOffId: "b" });
    expect(await screen.findByText(/do not seal it yet/)).toBeTruthy();
    expect(screen.getByText("Take it to Place b.")).toBeTruthy();
  });
});

describe("while the seller has no till on file", () => {
  const AMOUNT = "Amount the recipient pays you, if any";
  const openWithoutTill = (more: Partial<PageProps> = {}) => {
    port.takesPayOnDelivery.mockResolvedValue(false);
    setScreen("phone");
    return showPage(createElement(Page, { initial: draftOf(), startsAt: "destination", ...more }));
  };

  test("pay on delivery is offered with the till first, and with the way there", async () => {
    openWithoutTill({ startsAt: "payment" });
    expect(await screen.findByText("Set your till first")).toBeTruthy();
    expect(screen.queryByLabelText(AMOUNT)).toBeNull();
    const way = screen.getByRole("link", { name: "Set the till" });
    expect(way.getAttribute("href")).toBe("/organisation/till");
    expect(screen.getByText(/What you typed for this booking is kept on this device/)).toBeTruthy();
    expect(screen.getByText("Step 5 of 6")).toBeTruthy();
  });

  test("whoever may not set it hears who can, and gets no link", async () => {
    openWithoutTill({ startsAt: "payment", tillHref: null });
    expect(
      await screen.findByText(/An administrator of your organisation does this\./),
    ).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Set the till" })).toBeNull();
  });

  test("an amount a draft already has is said to be removed, and is not sent", async () => {
    openWithoutTill({
      initial: draftOf({ ...doorForm, payOnDelivery: "500" }),
      startsAt: "review",
    });
    expect(
      await screen.findByText(/^KES.500 removed\. Set your till first to be paid on delivery\.$/),
    ).toBeTruthy();
    await waitFor(() => expect(button("Confirm booking")).toHaveProperty("disabled", false));
    await press(button("Confirm booking"));
    expect(port.book.mock.calls[0]?.[0]).toMatchObject({ payOnDelivery: "0" });
  });

  test("a till that is gone at the last moment is refused plainly, and then asked for", async () => {
    setScreen("wide");
    showPage(createElement(Page, { initial: draftOf({ ...doorForm, payOnDelivery: "500" }) }));
    await toReview();
    port.takesPayOnDelivery.mockResolvedValue(false);
    port.book.mockRejectedValueOnce(refused(409, "till_needed"));
    await press(button("Confirm booking"));
    expect(await screen.findByText(/Your organisation has no till on file/)).toBeTruthy();
    expect(await screen.findByRole("link", { name: "Set the till" })).toBeTruthy();
    expect(screen.queryByLabelText(AMOUNT)).toBeNull();
  });
});

test("an amount is kept and sent while nobody can say if there is a till", async () => {
  port.takesPayOnDelivery.mockRejectedValue(refused(503, "unavailable"));
  open(draftOf({ ...doorForm, payOnDelivery: "500" }));
  await toReview();
  await press(button("Confirm booking"));
  expect(port.book.mock.calls[0]?.[0]).toMatchObject({ payOnDelivery: "500" });
});

describe("changing one part from the review", () => {
  const openReview = (form = doorForm) => {
    setScreen("phone");
    showPage(createElement(Page, { initial: draftOf(form), startsAt: "review" }));
    return screen.findByText("This is a quote until you confirm.");
  };
  const at = () => screen.getByRole("heading", { level: 1 }).textContent;

  test("goes straight back once it is right, and not before", async () => {
    await openReview();
    await press(button("Change recipient"));
    type("Recipient’s name", "");
    await press(button("Go back to check"));
    expect(screen.getByText("Type the recipient’s name.")).toBeTruthy();
    type("Recipient’s name", "Wanjiru");
    await press(button("Go back to check"));
    expect(at()).toBe("Check and confirm");
    expect(screen.getByText("Wanjiru")).toBeTruthy();
  });

  test("stops at another part that the change made wrong, and names it", async () => {
    await openReview({ ...doorForm, kind: "POINT", place: place("a") });
    await press(button("Change parcel"));
    type("Length, cm", "90");
    await press(button("Go back to check"));
    expect(at()).toBe("Where it goes");
    expect(screen.getByText("Your change also affects: Where it goes")).toBeTruthy();
    expect(screen.getAllByText("The parcel is too big for this place.").length).toBeGreaterThan(0);
  });

  test("stops at the service when the new price has none like it", async () => {
    await openReview();
    port.quote.mockResolvedValue({ ...quoteOf(), options: [] });
    await press(button("Change parcel"));
    type("Weight, kg", "9");
    await press(button("Go back to check"));
    expect(await screen.findByText("Your change also affects: How fast")).toBeTruthy();
    expect(at()).toBe("How fast");
  });

  test("the browser's Back from the part is the same as going back to check", async () => {
    await openReview();
    await press(button("Change parcel"));
    await act(async () => {
      window.history.back();
      await new Promise((resolve) => setTimeout(resolve, 10));
    });
    expect(at()).toBe("Check and confirm");
  });
});

describe("when the server says no", () => {
  async function refuse(error: Error) {
    port.book.mockRejectedValueOnce(error);
    open();
    await toReview();
    await press(button("Confirm booking"));
  }

  test("a changed price shows old and new, and books only after a second yes", async () => {
    const change = {
      quote_id: "q2",
      option_id: "o2",
      before: { amount: "250.00", currency: "KES" },
      after: { amount: "310.00", currency: "KES" },
    };
    await refuse(refused(409, "price_changed", { details: change }));
    expect(await screen.findByText(/It was KES.250 and is now KES.310/)).toBeTruthy();
    expect(port.book).toHaveBeenCalledTimes(1);
    await press(button(/^Confirm at KES.310$/));
    const [first, second] = port.book.mock.calls;
    expect(second?.[0].quote).toEqual({ quoteId: "q2", optionId: "o2" });
    expect(second?.[1]).not.toBe(first?.[1]);
    expect(port.enterAddress).toHaveBeenCalledTimes(1);
    expect(await screen.findByText("The parcel is booked")).toBeTruthy();
  });

  test("a recipient who must prepay is sent back to the amount", async () => {
    await refuse(refused(409, "recipient_must_prepay"));
    expect((await screen.findAllByText(/has to pay before we send/)).length).toBeGreaterThan(0);
    const amount = field("Amount the recipient pays you, if any");
    expect(amount.getAttribute("aria-invalid")).toBe("true");
    await waitFor(() => expect(document.activeElement).toBe(amount));
  });

  test.each<[ProblemCode, Record<string, unknown>, RegExp]>([
    [
      "daily_parcel_limit",
      { limit: 10, booked: 10, resets_at: "2026-12-25T21:00:00+00:00" },
      /can book 10 parcels a day.*from 26 December, 00:00/,
    ],
    [
      "declared_value_too_high",
      { maximum: { amount: "10000.00", currency: "KES" } },
      /worth up to KES.10,000/,
    ],
    ["staffed_point_needed", { first_parcels: 3, handed_over: 0 }, /first 3 parcels pass a pickup/],
    ["contents_refused", { categories: ["ALCOHOL", "CASH"] }, /do not carry this: Alcohol, Cash/],
    [
      "pickup_area_mismatch",
      { quoted_area: "Westlands", collection_area: "Karen" },
      /for a pickup in Westlands, but your collection address is now in Karen/,
    ],
    ["daily_parcel_limit", {}, /reached the number of parcels/],
    ["drop_off_unavailable", {}, /point you chose takes no parcels/],
  ])("%s says what to do next", async (code, details, words) => {
    await refuse(refused(409, code, { details }));
    expect((await screen.findAllByText(words)).length).toBeGreaterThan(0);
    expect(kept()[0]).toMatchObject({ attempt: null, refusal: { code, details } });
  });

  test("a moved collection address asks for a price from there", async () => {
    open();
    await toReview();
    port.book.mockRejectedValueOnce(refused(409, "pickup_area_mismatch"));
    let answer: (value: typeof collection) => void = () => undefined;
    port.collectionAddress.mockReturnValue(new Promise((resolve) => (answer = resolve)));
    await press(button("Confirm booking"));
    expect(button("Confirm booking")).toHaveProperty("disabled", true);
    await press(button("Confirm booking"));
    expect(port.book).toHaveBeenCalledTimes(1);
    answer({ ...collection, version: 3, area: "Nairobi CBD" });
    await waitFor(() =>
      expect(port.quote.mock.calls.at(-1)?.[0]).toMatchObject({ fromArea: "Nairobi CBD" }),
    );
    await waitFor(() => expect(button("Confirm booking")).toHaveProperty("disabled", false));
  });

  test("a list that changed is loaded again and asked again", async () => {
    open();
    await toReview();
    port.book.mockRejectedValueOnce(refused(409, "refused_goods_list_changed"));
    port.refusedGoods.mockResolvedValue({ version: 2, categories: ["CASH", "TOBACCO"] });
    await press(button("Confirm booking"));
    expect(await screen.findByRole("checkbox", { name: "Tobacco" })).toBeTruthy();
    expect(screen.getByRole<HTMLInputElement>("checkbox", { name: "None of these" }).checked).toBe(
      false,
    );
  });

  test("paused pay on delivery is a refusal, not something to keep asking", async () => {
    await refuse(refused(429, "pay_on_delivery_paused", { retryAt: Date.now() + 3_600_000 }));
    expect((await screen.findAllByText(/paused for your organisation/)).length).toBeGreaterThan(0);
    expect(kept()[0]).toMatchObject({ attempt: null });
    expect(port.book).toHaveBeenCalledTimes(1);
  });

  test("a field error lands on its field and keeps the rest", async () => {
    const fields = [
      { location: ["body", "recipient", "phone", "number"], kind: "value", message: "no" },
    ];
    await refuse(refused(422, "validation_failed", { fields }));
    await waitFor(() =>
      expect(field("Recipient’s phone number").getAttribute("aria-invalid")).toBe("true"),
    );
    expect(field("Address").value).toBe(doorForm.address);
  });

  test("an unknown refusal shows the server's words and its reference", async () => {
    await refuse(
      refused(409, unheardOf("brand_new"), { message: "Not today.", reference: "E7K4MQ29" }),
    );
    expect(await screen.findByText(/Not today\. Reference E7K4.MQ29/)).toBeTruthy();
    expect(kept()[0]).toMatchObject({ attempt: null, refusal: { code: "brand_new" } });
  });

  test("a copy of a booking that another tab has sent is never booked again", async () => {
    const draft = draftOf();
    store.save(owner, draft);
    port.book.mockRejectedValue(refused(422, "idempotency_key_reused"));
    open(draft);
    await toReview();
    await press(button("Confirm booking"));
    expect(await screen.findByText("This booking was sent before")).toBeTruthy();
    expect(screen.queryByText("Nothing is booked yet")).toBeNull();
    expect(kept()).toEqual([]);
    await press(button("Confirm booking"));
    expect(port.book.mock.calls.map(([, key]) => key)).toEqual([draft.key, draft.key]);
  });

  test.each<[number, ProblemCode, number]>([
    [409, "organisation_changed", 1],
    [401, "unauthenticated", 1],
    [429, "too_many_requests", 0],
  ])("%d %s never looked at the booking, so its key stays", async (status, code, lostSessions) => {
    const draft = draftOf();
    port.book.mockRejectedValueOnce(refused(status, code));
    open(draft);
    await toReview();
    await press(button("Confirm booking"));
    await waitFor(() => expect(kept()[0]).toMatchObject({ key: draft.key, attempt: null }));
    expect(onSessionLost).toHaveBeenCalledTimes(lostSessions);
  });

  test("an address that was refused books nothing", async () => {
    port.enterAddress.mockRejectedValueOnce(refused(422, "validation_failed"));
    open();
    await toReview();
    await press(button("Confirm booking"));
    expect(port.book).not.toHaveBeenCalled();
    expect(await screen.findByText("Nothing is booked yet")).toBeTruthy();
  });
});

describe("offline and unanswered", () => {
  test("offline it is saved on this device with its key, and is clearly not a booking", async () => {
    const draft = draftOf();
    open(draft, false);
    await press(button("Check the booking"));
    expect(screen.queryByRole("button", { name: "Confirm booking" })).toBeNull();
    await press(button("Save on this device"));
    expect(screen.getByText("Not booked: saved on this device only")).toBeTruthy();
    expect(screen.getByText(/Nothing has been booked and no rider will come/)).toBeTruthy();
    expect(screen.getByText("Not sent yet")).toBeTruthy();
    expect(document.querySelector("main, body")?.innerHTML).not.toContain("check-circle");
    expect(kept()).toHaveLength(1);
    expect(kept()[0]).toMatchObject({ key: draft.key, attempt: null });
    expect(port.book).not.toHaveBeenCalled();
    expect(port.quote).not.toHaveBeenCalled();
  });

  test("offline, what only the server knows is asked for later, not demanded now", async () => {
    port.refusedGoods.mockRejectedValue(lost());
    port.collectionAddress.mockRejectedValue(lost());
    open(draftOf({ ...doorForm, refusedGoods: null, fromArea: "" }), false);
    await press(button("Check the booking"));
    await press(button("Save on this device"));
    expect(kept()).toHaveLength(1);
  });

  test("offline, a place can be chosen later, and is asked for before it is sent", async () => {
    port.places.mockRejectedValue(lost());
    const form = { ...doorForm, kind: "LOCKER" as const, place: null, service: null };
    open(draftOf(form), false);
    expect(screen.getAllByText(/choose the place before you send it/).length).toBeGreaterThan(0);
    await press(button("Check the booking"));
    expect(screen.getByText(/Not chosen yet\. You choose it before you send/)).toBeTruthy();
    await press(button("Save on this device"));
    expect(kept()).toHaveLength(1);
    cleanup();
    showPage(createElement(Page, { initial: kept()[0] ?? null, startsAt: "review" }));
    expect(await screen.findByText("Still needed: Who gets it")).toBeTruthy();
    type("Phone number again", form.phone);
    await press(button("Go back to check"));
    expect(screen.getByText("Still needed: The parcel")).toBeTruthy();
    await press(screen.getByRole("checkbox", { name: "None of these" }));
    await press(screen.getByRole("checkbox", { name: /It contains nothing/ }));
    await press(button("Go back to check"));
    expect(screen.getByText("Still needed: Where it goes")).toBeTruthy();
    expect(screen.queryByText("Choose a place.")).toBeNull();
    expect(screen.queryByRole("button", { name: "Confirm booking" })).toBeNull();
  });

  test("a lost booking keeps its key while another organisation is open, so it is booked once", async () => {
    const draft = draftOf();
    port.book
      .mockRejectedValueOnce(lost())
      .mockRejectedValueOnce(refused(409, "organisation_changed"));
    open(draft);
    await toReview();
    await press(button("Confirm booking"));
    await waitFor(() => expect(port.book).toHaveBeenCalledTimes(2));
    expect(kept()[0]).toMatchObject({ key: draft.key });
    expect(kept()[0]?.attempt).not.toBeNull();
    cleanup();
    showPage(createElement(Page, { initial: null }));
    await waitFor(() => expect(kept()).toEqual([]));
    expect(new Set(port.book.mock.calls.map(([, key]) => key))).toEqual(new Set([draft.key]));
    expect(port.book).toHaveBeenCalledTimes(3);
  });

  test("a saved draft is never sent by itself, even when the network is back", async () => {
    store.save(owner, draftOf());
    const view = open(kept()[0] ?? null, false);
    view.rerender(pageElement(pageOf(kept()[0] ?? null, true)));
    await screen.findByRole("radio", { name: /Next day/ });
    expect(port.book).not.toHaveBeenCalled();
  });

  test("a complete draft opens on its price, and still waits for a yes", async () => {
    showPage(createElement(Page, { initial: draftOf(), startsAt: "review" }));
    expect(await screen.findByText("This is a quote until you confirm.")).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Check and confirm" })).toBeTruthy();
    expect(port.book).not.toHaveBeenCalled();
  });

  test("a draft that lacks what only the server offers is asked for it first", async () => {
    const initial = draftOf({ ...doorForm, service: null });
    showPage(createElement(Page, { initial, startsAt: "review" }));
    expect(await screen.findByText("Still needed: How fast")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Confirm booking" })).toBeNull();
    expect(screen.queryByText("Choose a service.")).toBeNull();
    expect(screen.queryByRole("alert")).toBeNull();
    await screen.findByRole("radio", { name: /Next day/ });
    await press(button("Go back to check"));
    expect(screen.getByText("Choose a service.")).toBeTruthy();
    await press(await screen.findByRole("radio", { name: /Next day/ }));
    await press(button("Go back to check"));
    expect(screen.getByRole("heading", { name: "Check and confirm" })).toBeTruthy();
  });

  test("without an answer it asks again with the same key, and then shows the first result", async () => {
    vi.useFakeTimers({ shouldAdvanceTime: true });
    try {
      port.book.mockRejectedValueOnce(lost()).mockRejectedValueOnce(lost());
      open();
      await toReview();
      await press(button("Confirm booking"));
      expect(await screen.findByText("We do not know yet if this was booked")).toBeTruthy();
      expect(screen.getByText(/Do not book it again/)).toBeTruthy();
      expect(kept()).toHaveLength(1);
      await act(() => vi.advanceTimersByTimeAsync(60_000));
      expect(await screen.findByText("The parcel is booked")).toBeTruthy();
      const keys = new Set(port.book.mock.calls.map(([, key]) => key));
      const bodies = new Set(port.book.mock.calls.map(([body]) => JSON.stringify(body)));
      expect(port.book.mock.calls.length).toBeGreaterThan(1);
      expect([keys.size, bodies.size]).toEqual([1, 1]);
      expect(kept()).toEqual([]);
    } finally {
      vi.useRealTimers();
    }
  });

  test("the person can ask again, and that uses the same key too", async () => {
    let ahead = 0;
    port.book.mockRejectedValue(lost());
    render(pageElement(pageOf(draftOf()), "en", () => Date.now() + ahead));
    await toReview();
    await press(button("Confirm booking"));
    const check = await screen.findByRole("button", { name: /Check again/ });
    const before = port.book.mock.calls.length;
    port.book.mockResolvedValue(receipt);
    await waitFor(() => expect(check.className).not.toContain("loading"));
    ahead = 1_000;
    await press(button(/Check again/));
    expect(await screen.findByText("The parcel is booked")).toBeTruthy();
    expect(port.book.mock.calls.length).toBeGreaterThan(before);
    expect(new Set(port.book.mock.calls.map(([, key]) => key)).size).toBe(1);
  });

  test("pressing confirm twice sends one booking", async () => {
    let answer: (value: never) => void = () => undefined;
    port.book.mockReturnValueOnce(new Promise((resolve) => (answer = resolve)));
    open();
    await toReview();
    const confirm = button("Confirm booking");
    await press(confirm);
    await press(confirm);
    expect(port.book).toHaveBeenCalledTimes(1);
    expect(kept()[0]?.attempt).not.toBeNull();
    answer({
      parcelId: "p1",
      trackingNumber: "4821709355128",
      total: { minor: 1, currency: "KES" },
      status: "BOOKED",
      needsContentsCheck: false,
    } as never);
    expect(await screen.findByText("The parcel is booked")).toBeTruthy();
  });

  test("a draft is deleted only after saying it cannot come back", async () => {
    store.save(owner, draftOf());
    open(kept()[0] ?? null);
    await press(button("Delete this draft"));
    const dialog = within(await screen.findByRole("dialog"));
    expect(dialog.getByText(/it cannot be brought back/)).toBeTruthy();
    expect(kept()).toHaveLength(1);
    await press(dialog.getByRole("button", { name: "Delete it" }));
    expect(kept()).toEqual([]);
  });
});

describe("saved recipients", () => {
  test("a picked number is sent as the server gave it, however it is shown", async () => {
    const { phone } = saved;
    open(draftOf({ ...doorForm, saved, phone, phoneAgain: phone }));
    await toReview();
    expect(screen.getByText("0712 000 111")).toBeTruthy();
    await press(button("Confirm booking"));
    expect(port.book.mock.calls[0]?.[0].recipient).toMatchObject({ phone, phoneAgain: phone });
  });

  test("picking one fills the form", async () => {
    open(draftOf(emptyForm));
    await press(button("Pick a saved recipient"));
    await press(await screen.findByRole("button", { name: /Achieng Odhiambo.*0712 000 111/ }));
    expect(field("Recipient’s name").value).toBe(saved.name);
    expect(field("Recipient’s phone number").value).toBe("0712 000 111");
    expect(field("Phone number again").value).toBe("0712 000 111");
  });

  test("picking one clears the mistakes it puts right, and only those", async () => {
    setScreen("phone");
    open(draftOf({ ...emptyForm, email: "nonsense" }));
    await press(button(/^Next:/));
    expect(screen.getByText("Type the recipient’s name.")).toBeTruthy();
    await press(button("Pick a saved recipient"));
    await press(await screen.findByRole("button", { name: /Achieng Odhiambo/ }));
    expect(screen.queryByText("Type the recipient’s name.")).toBeNull();
    expect(screen.queryByText(/needs? fixing/)).toBeNull();
    expect(field("Recipient’s name").getAttribute("aria-invalid")).toBeNull();
  });

  test("a clash with a colleague's change is settled field by field", async () => {
    const values = { id: "r1", name: saved.name, phone: "+254712000999", email: null };
    const clash = { version: 4, values, saved_at: "2026-12-24T11:09:00Z", saved_by: null };
    port.changeRecipient.mockRejectedValueOnce(refused(409, "stale_version", { clash }));
    open(draftOf({ ...doorForm, saved, phone: "0712 000 555", phoneAgain: "0712 000 555" }));
    await press(button("Update the saved recipient"));
    expect(await screen.findByText("Someone else changed this saved recipient")).toBeTruthy();
    const phone = () => screen.getByRole<HTMLInputElement>("textbox", { name: /s phone number$/ });
    expect(phone().value).toBe("0712 000 555");
    await press(screen.getByRole("radio", { name: /0712 000 999/ }));
    await press(button("Use these"));
    expect(phone().value).toBe("0712 000 999");
  });

  test("a number that is already saved is said plainly", async () => {
    port.saveRecipient.mockRejectedValueOnce(refused(409, "recipient_already_saved"));
    open();
    await press(button("Save this recipient"));
    expect(await screen.findByText(/already saved/)).toBeTruthy();
  });
});
