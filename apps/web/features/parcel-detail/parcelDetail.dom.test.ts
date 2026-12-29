// @vitest-environment happy-dom
import { cleanup, screen, waitFor, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { button, lost, press, refused, setScreen, showPage, type } from "../../lib/testing/page";
import { ParcelDetail } from "./ParcelDetail";
import type { Handoff, ParcelDetailPort, ParcelDetails, Party } from "./port";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const kes = (shillings: number) => ({ minor: shillings * 100, currency: "KES" });
const party = (kind: Party["kind"], more: Partial<Party> = {}): Party => ({
  kind,
  organisation: null,
  person: null,
  place: null,
  ...more,
});
const handoff = (from: Party, to: Party, more: Partial<Handoff> = {}): Handoff => ({
  movement: "TRANSFER",
  from,
  to,
  occurredAt: Date.parse("2026-12-23T07:00:00Z"),
  recordedAt: Date.parse("2026-12-23T07:01:00Z"),
  isUnconfirmed: false,
  isOnPaper: false,
  isCorrection: false,
  correctionId: null,
  ...more,
});
const parcel = (more: Partial<ParcelDetails> = {}): ParcelDetails => ({
  id: "p1",
  version: 3,
  asOf: Date.now(),
  trackingNumber: "4821709355128",
  status: "BOOKED",
  service: "NEXT_DAY",
  bookedAt: Date.parse("2026-12-22T07:00:00Z"),
  recipient: { name: "Achieng Odhiambo", phone: "+254712000111", email: null },
  destination: {
    kind: "POINT",
    name: "Mega Plaza",
    address: null,
    place: {
      area: "Kisumu",
      status: "active",
      hours: [{ weekday: 0, opens: "08:00", closes: "18:00" }],
    },
  },
  size: { lengthMm: 300, widthMm: 200, heightMm: 105, weightG: 2_500 },
  contents: "Two dresses",
  declaredValue: kes(3_000),
  payOnDelivery: kes(2_400),
  payOnDeliveryStatus: "EXPECTED",
  price: {
    total: kes(250),
    lines: [
      { kind: "carriage", amount: kes(200) },
      { kind: "platform", amount: kes(50) },
    ],
  },
  handoffs: [],
  hasEarlierHandoffs: false,
  pickupDeadline: null,
  deadlinePausedSince: null,
  failedAttempts: 0,
  cancellation: null,
  canCancel: false,
  refundOnCancel: null,
  canRequestReturn: false,
  askedBack: null,
  needsContentsCheck: false,
  isDroppedOff: false,
  collectedFrom: "Westlands",
  ...more,
});

const port = {
  load: vi.fn<ParcelDetailPort["load"]>(),
  cancel: vi.fn<ParcelDetailPort["cancel"]>(),
  requestReturn: vi.fn<ParcelDetailPort["requestReturn"]>(),
  keepPlace: vi.fn<ParcelDetailPort["keepPlace"]>(),
  denyAsking: vi.fn<ParcelDetailPort["denyAsking"]>(),
};
const open = (online = true, canKeepPlace = true) =>
  showPage(createElement(ParcelDetail, { port, parcelId: "p1", online, canKeepPlace }));

beforeEach(() => {
  vi.resetAllMocks();
  port.load.mockResolvedValue(parcel());
  port.cancel.mockResolvedValue({});
  port.requestReturn.mockResolvedValue({});
  port.keepPlace.mockResolvedValue({ keptUntil: Date.parse("2026-12-27T15:00:00Z") });
  setScreen("wide");
});
afterEach(cleanup);

describe("the parcel", () => {
  test("shows recipient, contents, price and who pays whom", async () => {
    open();
    expect(await screen.findByRole("heading", { level: 1, name: /4821/ })).toBeTruthy();
    for (const text of [
      "Achieng Odhiambo",
      "Mega Plaza, Kisumu",
      "Monday: 08:00–18:00",
      "30 × 20 × 10.5 cm",
      "2.5 kg",
      /KES.250$/,
      "Transport between areas",
      "Service fee",
      /The recipient pays you directly/,
    ]) {
      expect(screen.getByText(text)).toBeTruthy();
    }
    expect(screen.getByText(/^As of/)).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/111/);
    await press(screen.getByRole("button", { name: "Show the number" }));
    expect(screen.getByText("0712 000 111")).toBeTruthy();
  });

  test("the timeline has the newest first, and names nobody outside the organisation", async () => {
    port.load.mockResolvedValue(
      parcel({
        handoffs: [
          handoff(
            party("SELLER", { person: "Grace Njeri" }),
            party("RIDER", { organisation: "Mwendo Carriers" }),
            { isOnPaper: true },
          ),
          handoff(party("RIDER"), party("COMPARTMENT", { place: "Kisumu Mega Plaza" }), {
            isUnconfirmed: true,
          }),
        ],
        hasEarlierHandoffs: true,
      }),
    );
    open();
    const items = await screen.findAllByRole("listitem");
    const moves = items.map((item) => item.textContent).filter((text) => text.includes("From "));
    expect(moves[0]).toContain("From Rider to Locker, Kisumu Mega Plaza");
    expect(moves[0]).toContain("Unconfirmed");
    expect(moves[0]).toContain("Unknown");
    expect(moves[1]).toContain("From Grace Njeri to Rider at Mwendo Carriers");
    expect(moves[1]).toContain("Signed for on paper");
    expect(screen.getByText(/earlier hand-offs/)).toBeTruthy();
  });

  test("one unconfirmed hand-off is said at the top, and the parcel keeps its own status", async () => {
    port.load.mockResolvedValue(
      parcel({
        status: "AT_POINT",
        handoffs: [handoff(party("RIDER"), party("LOCATION"), { isUnconfirmed: true })],
      }),
    );
    open();
    expect(await screen.findByText("One hand-off is not confirmed yet")).toBeTruthy();
    expect(screen.getByText("At pickup point")).toBeTruthy();
  });

  test("other pages are offered only when they exist, and a label only before collection", async () => {
    const links = { another: "/book?like=p1", label: "/parcels/p1/label" };
    const show = () =>
      showPage(
        createElement(ParcelDetail, {
          port,
          parcelId: "p1",
          online: true,
          canKeepPlace: true,
          links,
        }),
      );
    show();
    const label = await screen.findByRole("link", { name: "Print or share the label" });
    expect(label.getAttribute("href")).toBe("/parcels/p1/label");
    expect(screen.getByRole("link", { name: "Book another like this" })).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Report a problem" })).toBeNull();
    cleanup();
    port.load.mockResolvedValue(parcel({ status: "IN_TRANSIT" }));
    show();
    await screen.findByText("Achieng Odhiambo");
    expect(screen.queryByRole("link", { name: "Print or share the label" })).toBeNull();
  });

  test("an address is written once, although the server also names it", async () => {
    const destination = {
      kind: "DOOR" as const,
      name: "Blue gate",
      address: { text: "House 9", landmark: "Blue gate" },
      place: null,
    };
    port.load.mockResolvedValue(parcel({ destination }));
    open();
    expect(await screen.findByText("House 9, Blue gate")).toBeTruthy();
  });

  test("facts that only sometimes apply are shown when they do", async () => {
    port.load.mockResolvedValue(
      parcel({
        pickupDeadline: Date.parse("2026-12-27T15:00:00Z"),
        failedAttempts: 2,
        payOnDelivery: null,
        cancellation: { reason: "SOLD_ELSEWHERE", note: "Sold to a neighbour" },
      }),
    );
    open();
    expect(await screen.findByText(/To be collected by 27 December, 18:00/)).toBeTruthy();
    expect(screen.getByText("2 delivery attempts did not succeed.")).toBeTruthy();
    expect(screen.getByText("The recipient pays nothing.")).toBeTruthy();
    expect(screen.getByText(/Sold to someone else.*neighbour/)).toBeTruthy();
  });

  test.each([
    [404, "not_found", "We could not find this parcel"],
    [403, "missing_permission", "You cannot see this"],
    [500, "internal", "We could not load this parcel"],
  ])("%d is told apart from the others", async (status, code, title) => {
    port.load.mockRejectedValue(refused(status, code));
    open();
    expect(await screen.findByText(title)).toBeTruthy();
    expect(screen.getByRole("link", { name: /Parcels$/ })).toBeTruthy();
  });

  test("offline keeps what was loaded and says it may be old", async () => {
    open(false);
    expect(await screen.findByText("This parcel may have moved since then")).toBeTruthy();
    expect(screen.getByText("Achieng Odhiambo")).toBeTruthy();
  });
});

describe("before the parcel is handed over", () => {
  test("a parcel whose contents must be seen says not to seal it, until it has left", async () => {
    port.load.mockResolvedValue(parcel({ needsContentsCheck: true, isDroppedOff: true }));
    open();
    expect(await screen.findByText("Do not seal this parcel yet")).toBeTruthy();
    expect(screen.getByText("You take it to a pickup point")).toBeTruthy();
    cleanup();
    port.load.mockResolvedValue(parcel({ needsContentsCheck: true, status: "IN_TRANSIT" }));
    open();
    await screen.findByText("Achieng Odhiambo");
    expect(screen.queryByText("Do not seal this parcel yet")).toBeNull();
    expect(screen.queryByRole("button", { name: "Keep a place" })).toBeNull();
  });

  test("a place that ran out can be taken again, and says until when", async () => {
    open();
    await press(await screen.findByRole("button", { name: "Keep a place" }));
    expect(port.keepPlace).toHaveBeenCalledWith({ parcelId: "p1" }, expect.any(String));
    expect(await screen.findByText("A place is kept until 27 December, 18:00")).toBeTruthy();
  });

  test.each([
    ["no_capacity", "This place is full"],
    ["location_unavailable", "This place takes no parcels at the moment"],
    ["not_possible_in_this_state", "This is no longer possible"],
  ])("%s says what is left to do", async (code, title) => {
    port.keepPlace.mockRejectedValue(refused(409, code));
    open();
    await press(await screen.findByRole("button", { name: "Keep a place" }));
    expect(await screen.findByText(title)).toBeTruthy();
  });

  test("it is not offered for a door, nor to someone who may not book", async () => {
    open(true, false);
    await screen.findByText("Achieng Odhiambo");
    expect(screen.queryByRole("button", { name: "Keep a place" })).toBeNull();
    cleanup();
    const address = { text: "House 9", landmark: null };
    port.load.mockResolvedValue(
      parcel({ destination: { kind: "DOOR", name: "House 9", address, place: null } }),
    );
    open();
    await screen.findByText("Achieng Odhiambo");
    expect(screen.queryByRole("button", { name: "Keep a place" })).toBeNull();
  });
});

describe("what the person may do", () => {
  test("actions appear only when the server allows them", async () => {
    open();
    await screen.findByText("Achieng Odhiambo");
    expect(screen.queryByRole("button", { name: "Cancel this parcel" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Ask for a return" })).toBeNull();
  });

  async function openCancel() {
    port.load.mockResolvedValue(parcel({ canCancel: true }));
    open();
    await press(await screen.findByRole("button", { name: "Cancel this parcel" }));
    return within(await screen.findByRole("dialog"));
  }

  test.each([
    ["nothing is said of the fee while refunds do not run", false, kes(250), null],
    ["nothing is said while the server says nothing", true, null, null],
    ["the whole sum is named once both hold", true, kes(250), /^You get the full KES.250 back/],
  ])("%s", async (_, promisesRefund, refundOnCancel, words) => {
    port.load.mockResolvedValue(parcel({ canCancel: true, refundOnCancel }));
    showPage(
      createElement(ParcelDetail, {
        port,
        parcelId: "p1",
        online: true,
        canKeepPlace: true,
        promisesRefund,
      }),
    );
    await press(await screen.findByRole("button", { name: "Cancel this parcel" }));
    const dialog = within(await screen.findByRole("dialog"));
    expect(dialog.queryByText(/refund|back, the same way/i) !== null).toBe(words !== null);
    if (words) expect(dialog.getByText(words)).toBeTruthy();
  });

  test("cancelling states the consequence before anything is sent", async () => {
    const dialog = await openCancel();
    expect(dialog.getByText(/this cannot be undone/)).toBeTruthy();
    expect(port.cancel).not.toHaveBeenCalled();
    await press(dialog.getByRole("radio", { name: "The buyer did not pay" }));
    type("Note, if you want", " waited two days ");
    port.load.mockResolvedValue(parcel({ status: "CANCELLED" }));
    await press(dialog.getByRole("button", { name: "Cancel the parcel" }));
    expect(port.cancel).toHaveBeenCalledWith(
      {
        parcelId: "p1",
        version: 3,
        reason: "NOT_PAID",
        note: "waited two days",
        willPayBack: false,
      },
      expect.any(String),
    );
    const said = await screen.findByText("The parcel is cancelled");
    await waitFor(() => expect(document.activeElement?.contains(said)).toBe(true));
    expect(document.activeElement).not.toBe(document.body);
    expect(await screen.findByText("Cancelled")).toBeTruthy();
  });

  test("no reason is chosen for anyone, and one is asked for on cancelling", async () => {
    const dialog = await openCancel();
    const reasons = dialog.getAllByRole<HTMLInputElement>("radio");
    expect(reasons.some(({ checked }) => checked)).toBe(false);
    expect(dialog.queryByText("Choose a reason.")).toBeNull();
    await waitFor(() =>
      expect(document.activeElement).toBe(dialog.getByRole("button", { name: "Keep the parcel" })),
    );
    await press(dialog.getByRole("button", { name: "Cancel the parcel" }));
    expect(port.cancel).not.toHaveBeenCalled();
    expect(dialog.getByText("Choose a reason.")).toBeTruthy();
    expect(document.activeElement).toBe(reasons[0]);
    await press(dialog.getByRole("radio", { name: "Another reason" }));
    expect(dialog.queryByText("Choose a reason.")).toBeNull();
    await press(dialog.getByRole("button", { name: "Cancel the parcel" }));
    expect(port.cancel.mock.calls[0]?.[0]).toMatchObject({ reason: "OTHER" });
  });

  test("a parcel that changed meanwhile is loaded again and keeps what was typed", async () => {
    port.cancel.mockRejectedValueOnce(refused(409, "stale_version"));
    const dialog = await openCancel();
    type("Note, if you want", "my note");
    await press(dialog.getByRole("radio", { name: "I changed my mind" }));
    port.load.mockResolvedValue(parcel({ canCancel: true, version: 4 }));
    await press(dialog.getByRole("button", { name: "Cancel the parcel" }));
    expect(await dialog.findByText("This parcel has just changed")).toBeTruthy();
    expect(screen.getByLabelText<HTMLTextAreaElement>("Note, if you want").value).toBe("my note");
    await waitFor(() => expect(port.load.mock.calls.length).toBeGreaterThan(2));
    await press(dialog.getByRole("button", { name: "Cancel the parcel" }));
    expect(port.cancel.mock.calls[1]?.[0]).toMatchObject({ version: 4 });
    expect(port.cancel.mock.calls[1]?.[1]).not.toBe(port.cancel.mock.calls[0]?.[1]);
  });

  test("when the moment has passed only closing is left", async () => {
    port.cancel.mockRejectedValue(refused(409, "not_possible_in_this_state"));
    const dialog = await openCancel();
    await press(dialog.getByRole("radio", { name: "I changed my mind" }));
    port.load.mockResolvedValue(parcel({ status: "IN_TRANSIT" }));
    await press(dialog.getByRole("button", { name: "Cancel the parcel" }));
    expect(await dialog.findByText("This is no longer possible")).toBeTruthy();
    await waitFor(() =>
      expect(dialog.queryByRole("button", { name: "Cancel the parcel" })).toBeNull(),
    );
  });

  test("without an answer it asks again with the same key", async () => {
    port.cancel.mockRejectedValueOnce(lost());
    const dialog = await openCancel();
    await press(dialog.getByRole("radio", { name: "I changed my mind" }));
    await press(dialog.getByRole("button", { name: "Cancel the parcel" }));
    expect(await dialog.findByText("We do not know if this went through")).toBeTruthy();
    await press(dialog.getByRole("button", { name: "Check again" }));
    expect(port.cancel.mock.calls[1]).toEqual(port.cancel.mock.calls[0]);
  });

  test("a buyer who has paid: the seller promises the money back, and only then it goes on", async () => {
    const owed = { amount: "2400.00", currency: "KES" };
    port.cancel.mockRejectedValueOnce(refused(409, "pay_back_first", { details: { owed } }));
    const dialog = await openCancel();
    await press(dialog.getByRole("radio", { name: "I changed my mind" }));
    await press(dialog.getByRole("button", { name: "Cancel the parcel" }));
    expect(await dialog.findByText(/^The recipient has paid you KES.2,400$/)).toBeTruthy();
    expect(port.cancel.mock.calls[0]?.[0]).toMatchObject({ willPayBack: false });
    port.cancel.mockRejectedValueOnce(lost());
    await press(dialog.getByRole("button", { name: "I will send it back. Go on" }));
    expect(port.cancel.mock.calls[1]?.[0]).toMatchObject({ willPayBack: true });
    await press(await dialog.findByRole("button", { name: "Check again" }));
    expect(port.cancel.mock.calls[2]).toEqual(port.cancel.mock.calls[1]);
  });

  test("a return states its consequence and is sent once", async () => {
    port.load.mockResolvedValue(parcel({ canRequestReturn: true }));
    open();
    await press(await screen.findByRole("button", { name: "Ask for a return" }));
    const dialog = within(await screen.findByRole("dialog"));
    expect(dialog.getByText(/will no longer be able to collect it/)).toBeTruthy();
    await press(dialog.getByRole("button", { name: "Bring it back" }));
    expect(port.requestReturn).toHaveBeenCalledTimes(1);
    expect(await screen.findByText("The return is planned")).toBeTruthy();
    expect(button("Ask for a return")).toBeTruthy();
  });
});

describe("a parcel that comes back", () => {
  const openBack = (askedBack: ParcelDetails["askedBack"], canDeny = true) => {
    port.load.mockResolvedValue(parcel({ status: "RETURNING", askedBack }));
    showPage(
      createElement(ParcelDetail, {
        ...{ port, parcelId: "p1", online: true, canKeepPlace: true, canDeny },
      }),
    );
  };
  const ourWord = { by: "OUR_STAFF", staffReason: "SELLER_ASKED" } as const;
  const deny = async () => {
    await press(await screen.findByRole("button", { name: "Nobody of us asked for that" }));
    const dialog = within(await screen.findByRole("dialog"));
    await press(dialog.getByRole("button", { name: "Nobody asked for it" }));
    return dialog;
  };

  test("a seller who never asked says so once", async () => {
    port.denyAsking.mockResolvedValue({});
    openBack(ourWord);
    await deny();
    expect(port.denyAsking).toHaveBeenCalledExactlyOnceWith({ parcelId: "p1" }, expect.any(String));
    expect(await screen.findByText("You told us that nobody asked for it")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Nobody of us asked for that" })).toBeNull();
  });

  test("a colleague of the seller who said it before is told so", async () => {
    port.denyAsking.mockRejectedValue(refused(409, "already_said"));
    openBack(ourWord);
    const dialog = await deny();
    expect(await dialog.findByText("Your shop told us already")).toBeTruthy();
    expect(dialog.queryByRole("button", { name: "Nobody asked for it" })).toBeNull();
  });

  test.each([
    [{ by: "SELLER", staffReason: null }, "Your shop asked for this parcel back"],
    [
      { by: "OUR_STAFF", staffReason: "PLACE_CLOSES" },
      "It comes back to you, because the place closes",
    ],
  ] as const)("another reason is only said", async (askedBack, words) => {
    openBack(askedBack);
    expect(await screen.findByText(words)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Nobody of us asked for that" })).toBeNull();
  });

  test("a seller who has it only by our word finds where to say that they never got it", async () => {
    const back = { ...handoff(party("RIDER"), party("SELLER")), isCorrection: true };
    port.load.mockResolvedValue(parcel({ status: "RETURNED", handoffs: [back] }));
    const links = { withMe: "/with-me" };
    showPage(
      createElement(ParcelDetail, {
        ...{ port, parcelId: "p1", online: true, canKeepPlace: true, links },
      }),
    );
    const way = await screen.findByRole("link", { name: "I never got it" });
    expect(way.getAttribute("href")).toBe("/with-me");
  });

  test("whoever may not ask for it back is not offered to deny it", async () => {
    openBack(ourWord, false);
    expect(await screen.findByText(/because your shop asked for it$/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Nobody of us asked for that" })).toBeNull();
  });
});

describe("a payment on delivery", () => {
  const claimed = { status: "AT_POINT", payOnDeliveryStatus: "CLAIMED_PAID" } as const;
  const openWith = (more: Partial<ParcelDetails>, payment: string | null = "/pay-on-delivery") => {
    port.load.mockResolvedValue(parcel(more));
    return showPage(
      createElement(ParcelDetail, {
        port,
        parcelId: "p1",
        online: true,
        canKeepPlace: true,
        links: payment ? { payment } : {},
      }),
    );
  };

  test("a claim is said to be unchecked and leads to where it is answered", async () => {
    openWith(claimed);
    expect(await screen.findByText(/says KES.2,400 is paid: not checked/)).toBeTruthy();
    expect(screen.getByText(/Check your own M-Pesa messages first/)).toBeTruthy();
    const way = screen.getByRole("link", { name: "Check and answer" });
    expect(way.getAttribute("href")).toBe("/pay-on-delivery");
    const tag = screen.getByText("Buyer says paid: not checked").closest(".ant-tag");
    expect(tag?.className).toMatch(/attention/);
  });

  test("whoever may not answer sees the claim and no way to answer", async () => {
    openWith(claimed, null);
    expect(await screen.findByText(/not checked$/, { selector: "div" })).toBeTruthy();
    expect(screen.queryByRole("link", { name: /answer|pay on delivery/i })).toBeNull();
  });

  test("a paused deadline says so, and the old date is not shown as if it stood", async () => {
    const pickupDeadline = Date.parse("2026-12-27T15:00:00Z");
    openWith({
      ...claimed,
      pickupDeadline,
      deadlinePausedSince: Date.parse("2026-12-24T11:07:00Z"),
    });
    expect(await screen.findByText("The time to collect is paused")).toBeTruthy();
    expect(screen.getByText(/stands still since 24 December, 14:07/)).toBeTruthy();
    expect(screen.queryByText(/To be collected by/)).toBeNull();
  });

  test("nobody is asked about a parcel that has ended, and an answered one shows its answer", async () => {
    openWith({ ...claimed, status: "RETURNED" });
    expect(await screen.findByText("Buyer says paid: not checked")).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Check and answer" })).toBeNull();
    cleanup();
    openWith({ payOnDeliveryStatus: "CONFIRMED" });
    expect(await screen.findByText("Seller confirmed")).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Open pay on delivery" })).toBeNull();
  });
});
