// @vitest-environment happy-dom
import { act, cleanup, screen, waitFor, within } from "@testing-library/react";
import { createElement, useState } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import {
  button,
  field,
  lost,
  pageElement,
  press,
  refused,
  setScreen,
  showPage,
  type,
} from "../../lib/testing/page";
import { Booking } from "./Booking";
import { type Draft, newDraft } from "./drafts";
import { deviceDrafts } from "./draftStorage";
import { emptyForm } from "./model";
import { doorForm, fakeBookingPort, fakeStorage, place, quoteOf, saved } from "./testing";
import { useOutbox } from "./useOutbox";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

const owner = { personId: "p", organisationId: "o" };
let storage = fakeStorage();
let store = deviceDrafts(() => storage, window);
let port = fakeBookingPort();
const onWork = vi.fn();
const onSessionLost = vi.fn();
const collectionArea = { read: () => "", write: vi.fn() };

let made = 0;
const draftOf = (form = doorForm): Draft => newDraft(() => `draft-key-${(made += 1)}`, 1, form);

function Page({ initial, online = true }: { initial: Draft | null; online?: boolean }) {
  const outbox = useOutbox({ store, book: port.book, owner, online });
  const [round, setRound] = useState(0);
  return createElement(Booking, {
    key: round,
    port,
    outbox,
    online,
    initial: round === 0 ? initial : null,
    collectionArea,
    onWork,
    onSessionLost,
    access: { canPick: true, canSave: true },
    onAnother: () => setRound(round + 1),
    onDiscarded: vi.fn(),
  });
}
const pageOf = (initial: Draft | null, online = true) => createElement(Page, { initial, online });
const open = (initial: Draft | null = draftOf(), online = true) =>
  showPage(pageOf(initial, online));
const kept = () => store.list(owner);

async function toReview() {
  await screen.findByRole("radio", { name: /Next day/ });
  await press(button("Check the booking"));
  await screen.findByRole("heading", { name: "Is everything right?" });
}

beforeEach(() => {
  vi.clearAllMocks();
  storage = fakeStorage();
  store = deviceDrafts(() => storage, window);
  port = fakeBookingPort();
  setScreen("wide");
});
afterEach(cleanup);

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
    expect(onWork).toHaveBeenLastCalledWith(null);
  });

  test("on a phone it is one step at a time, and stops at what is missing", async () => {
    setScreen("phone");
    open(draftOf(emptyForm));
    expect(screen.getByText("Step 1 of 5")).toBeTruthy();
    await press(button("Next"));
    expect(screen.getByText("Type the recipient’s name.")).toBeTruthy();
    await waitFor(() => expect(document.activeElement).toBe(field("Recipient’s name")));
    type("Recipient’s name", "Achieng");
    type("Recipient’s phone number", "0712 000 111");
    type("Phone number again", "0712 000 112");
    await press(button("Next"));
    expect(screen.getByText("The two phone numbers are not the same.")).toBeTruthy();
    type("Phone number again", "0712 000 111");
    await press(button("Next"));
    expect(screen.getByText("Step 2 of 5")).toBeTruthy();
    await press(button(/^Small/));
    expect(field("Length, cm").value).toBe("30");
    await press(button("Back"));
    expect(field("Recipient’s name").value).toBe("Achieng");
  });

  test("a place the parcel does not fit cannot be chosen and says why", async () => {
    open(draftOf({ ...doorForm, kind: "POINT" }));
    const small = await screen.findByRole<HTMLInputElement>("radio", { name: /Place b/ });
    expect(small.disabled).toBe(true);
    expect(screen.getByText("The parcel is too big for this place.")).toBeTruthy();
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

  test("a locker takes no pay on delivery and says why", async () => {
    open(draftOf({ ...doorForm, kind: "LOCKER", payOnDelivery: "500" }));
    expect(field("Amount the recipient pays you, if any").disabled).toBe(true);
    expect(screen.getByText(/Not possible with a locker/)).toBeTruthy();
    await screen.findByRole("radio", { name: /Place a/ });
  });

  test("a service without a price says why", async () => {
    open();
    expect(await screen.findByText(/Same day: We do not serve this route yet/)).toBeTruthy();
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
    await press(button("Confirm booking"));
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
    await refuse(refused(409, "brand_new", { message: "Not today.", reference: "E7K4MQ29" }));
    expect(await screen.findByText(/Not today\. Reference E7K4.MQ29/)).toBeTruthy();
    expect(kept()[0]).toMatchObject({ attempt: null, refusal: { code: "brand_new" } });
  });

  test.each([
    [409, "organisation_changed", 1],
    [401, "not_signed_in", 1],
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
    expect(screen.getByText("Saved on this device only")).toBeTruthy();
    expect(screen.getByText(/This is not a booking yet/)).toBeTruthy();
    expect(kept()).toHaveLength(1);
    expect(kept()[0]).toMatchObject({ key: draft.key, attempt: null });
    expect(port.book).not.toHaveBeenCalled();
    expect(port.quote).not.toHaveBeenCalled();
  });

  test("a saved draft is never sent by itself, even when the network is back", async () => {
    store.save(owner, draftOf());
    const view = open(kept()[0] ?? null, false);
    view.rerender(pageElement(pageOf(kept()[0] ?? null, true)));
    await screen.findByRole("radio", { name: /Next day/ });
    expect(port.book).not.toHaveBeenCalled();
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
  test("picking one fills the form", async () => {
    open(draftOf(emptyForm));
    await press(button("Pick a saved recipient"));
    await press(await screen.findByRole("button", { name: /Achieng Odhiambo/ }));
    expect(field("Recipient’s name").value).toBe(saved.name);
    expect(field("Phone number again").value).toBe(saved.phone);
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
    await press(screen.getByRole("radio", { name: /\+254712000999/ }));
    await press(button("Use these"));
    expect(phone().value).toBe("+254712000999");
  });

  test("a number that is already saved is said plainly", async () => {
    port.saveRecipient.mockRejectedValueOnce(refused(409, "recipient_already_saved"));
    open();
    await press(button("Save this recipient"));
    expect(await screen.findByText(/already saved/)).toBeTruthy();
  });
});
