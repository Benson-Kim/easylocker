// @vitest-environment happy-dom
import { cleanup, screen, waitFor, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { unreachable } from "../../lib/api/problem";
import {
  button,
  lost,
  press,
  refused,
  setScreen,
  showPage,
  type,
  unheardOf,
} from "../../lib/testing/page";
import { payOnDeliveryAdapter } from "./adapter";
import { PayOnDelivery } from "./PayOnDelivery";
import type { DuePayment, PaymentPage, PayOnDeliveryPort } from "./port";
import type { PayOnDeliveryOptions } from "./usePayOnDelivery";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const MINUTE = 60_000;
const claimed = (more: Partial<DuePayment> = {}): DuePayment => ({
  parcelId: "p1",
  version: 2,
  status: "CLAIMED_PAID",
  trackingNumber: "4820552819063",
  recipientName: "Peter Kiprono",
  amount: { minor: 350_000, currency: "KES" },
  till: { number: "000000" },
  bookedAt: Date.parse("2026-12-20T07:00:00Z"),
  claimedAt: Date.now() - 5 * MINUTE,
  pausedSince: null,
  answer: null,
  ...more,
});
const expected = (more: Partial<DuePayment> = {}) =>
  claimed({
    parcelId: "p2",
    version: 1,
    status: "EXPECTED",
    recipientName: "Brian Mutua",
    claimedAt: null,
    ...more,
  });
const confirmed = (more: Partial<DuePayment> = {}) =>
  claimed({
    parcelId: "p3",
    version: 3,
    status: "CONFIRMED",
    recipientName: "Rose Akinyi",
    answer: { at: Date.now() - MINUTE, by: "colleague", reason: null, note: null },
    ...more,
  });
const page = (more: Partial<PaymentPage> = {}): PaymentPage => ({
  asOf: Date.now(),
  payments: [claimed(), expected(), confirmed()],
  nextCursor: null,
  hasTill: null,
  ...more,
});

const load = vi.fn<PayOnDeliveryPort["load"]>();
const answer = vi.fn<PayOnDeliveryPort["answer"]>();
const inClash = vi.fn<PayOnDeliveryPort["inClash"]>();
const open = (more: Partial<PayOnDeliveryOptions> = {}) =>
  showPage(
    createElement(PayOnDelivery, {
      port: { load, answer, inClash },
      online: true,
      tillHref: "/organisation/till",
      ...more,
    }),
  );
const received = () => screen.findByRole("button", { name: /^Money received: Peter/ });
const notReceived = () => screen.findByRole("button", { name: /^Not received: Peter/ });
const letGo = () => screen.findByRole("button", { name: /^Let go without payment: Peter/ });
const dialog = async () => within(await screen.findByRole("dialog"));

beforeEach(() => {
  load.mockReset().mockResolvedValue(page());
  answer.mockReset().mockImplementation(async ({ version }) => ({
    version: version + 1,
    status: "CONFIRMED",
    at: Date.now(),
  }));
  inClash.mockReset().mockReturnValue(null);
  setScreen("phone");
});
afterEach(cleanup);

describe("the list", () => {
  test("those who wait for an answer come first, then expected, then answered", async () => {
    load.mockResolvedValue(page({ payments: [confirmed(), expected(), claimed()] }));
    open();
    await received();
    expect(screen.getAllByRole("heading", { level: 2 }).map((one) => one.textContent)).toEqual([
      "Buyer says paid: 1",
      "Expected: 1",
      "Answered: 1",
    ]);
  });

  test("a claim is amber and unchecked, with no tick, and only a confirmed one is green", async () => {
    open();
    const claim = (await screen.findByText("Buyer says paid: not checked")).closest(".ant-tag");
    expect(claim?.className).toMatch(/attention/);
    expect(claim?.className).not.toMatch(/done/);
    expect(claim?.querySelector(".anticon-check-circle")).toBeNull();
    const done = screen.getByText("Seller confirmed").closest(".ant-tag");
    expect(done?.className).toMatch(/done/);
    expect(document.querySelectorAll(".anticon-check-circle, .anticon-check")).toHaveLength(1);
  });

  test("says that the time to collect stands still, and since when", async () => {
    load.mockResolvedValue(page({ payments: [claimed({ pausedSince: Date.now() })] }));
    open();
    expect(await screen.findByText(/The time to collect is paused since today/)).toBeTruthy();
  });

  test("nothing is counted while there may be more, and the next page is asked for", async () => {
    load.mockResolvedValue(page({ nextCursor: "next" }));
    open();
    await received();
    expect(screen.getByRole("heading", { name: "Buyer says paid" })).toBeTruthy();
    await press(button(/Next/));
    expect(load.mock.calls.at(-1)?.[0]).toBe("next");
  });

  test("each state takes only the answers the server takes for it", async () => {
    load.mockResolvedValue(page({ payments: [expected(), confirmed({ status: "DISPUTED" })] }));
    open();
    await screen.findByText("Brian Mutua");
    const names = screen
      .getAllByRole("button", { name: /:/ })
      .map((one) => one.getAttribute("aria-label")?.split(",")[0]);
    expect(names).toEqual([
      "Money received: Brian Mutua",
      "Let go without payment: Brian Mutua",
      "Let go without payment: Rose Akinyi",
    ]);
  });

  test("a wide screen shows the same answers in a table", async () => {
    setScreen("wide");
    open();
    expect(await received()).toBeTruthy();
    // Each group has a table of its own, and they do not all come at once.
    await waitFor(() =>
      expect(screen.getAllByRole("columnheader", { name: "Buyer" })).toHaveLength(3),
    );
    expect(screen.getAllByRole("columnheader", { name: "Did it arrive?" })).toHaveLength(2);
    expect(screen.queryByRole("columnheader", { name: "Recipient" })).toBeNull();
  });

  test.each(["phone", "wide"] as const)("letting go looks lesser on a %s screen", async (size) => {
    setScreen(size);
    open();
    expect((await letGo()).className).toMatch(/ant-btn-text/);
    expect((await received()).className).not.toMatch(/ant-btn-text/);
    expect((await notReceived()).className).not.toMatch(/ant-btn-text/);
  });

  test("the till is whole only for whoever may change it", async () => {
    open();
    await press(await received());
    expect((await dialog()).getByText(/to your till 000000\./)).toBeTruthy();
    cleanup();
    load.mockResolvedValue(page({ payments: [claimed({ till: { endsIn: "00" } })] }));
    open({ tillHref: null });
    await press(await received());
    expect((await dialog()).getByText(/to your till ending in 00\./)).toBeTruthy();
  });
});

describe("answering", () => {
  test("asks once, says to check M-Pesa first and that it cannot be undone", async () => {
    open();
    await press(await received());
    const asked = await dialog();
    expect(asked.getByText(/your own M-Pesa messages first/)).toBeTruthy();
    expect(asked.getByText(/This cannot be undone/)).toBeTruthy();
    expect(answer).not.toHaveBeenCalled();
    await waitFor(() =>
      expect(document.activeElement).toBe(asked.getByRole("button", { name: "Go back" })),
    );
    await press(asked.getByRole("button", { name: "Go back" }));
    expect(answer).not.toHaveBeenCalled();
  });

  test("after a yes it is sent once, with what was seen, and what happened is read out", async () => {
    open();
    await press(await received());
    await press((await dialog()).getByRole("button", { name: "Yes, I have the money" }));
    expect(answer).toHaveBeenCalledTimes(1);
    expect(answer.mock.calls[0]?.[0]).toEqual({
      parcelId: "p1",
      version: 2,
      answer: { kind: "confirm" },
    });
    const news = await screen.findByText(/^KES.3,500 from Peter Kiprono is confirmed$/);
    await waitFor(() => expect(document.activeElement?.contains(news)).toBe(true));
    expect(document.activeElement?.querySelector("[role=status]")).toBeTruthy();
    // The list was read before the answer, and still must not ask for it again.
    expect(screen.queryByRole("button", { name: /^Money received: Peter/ })).toBeNull();
    expect(screen.getByText(/^You confirmed it today/)).toBeTruthy();
    expect(load.mock.calls.length).toBeGreaterThan(1);
  });

  test("money that did not arrive promises no case, and says what stays possible", async () => {
    answer.mockResolvedValue({ version: 3, status: "DISPUTED", at: Date.now() });
    open();
    await press(await notReceived());
    const asked = await dialog();
    expect(asked.getByText(/your own M-Pesa messages first/)).toBeTruthy();
    expect(asked.getByText(/This cannot be undone/)).toBeTruthy();
    expect(asked.queryByText(/case/)).toBeNull();
    await press(asked.getByRole("button", { name: "Yes, it did not arrive" }));
    expect(answer.mock.calls[0]?.[0].answer).toEqual({ kind: "dispute" });
    expect(await screen.findByText(/^You said KES.3,500 from Peter Kiprono did not/)).toBeTruthy();
    expect(await letGo()).toBeTruthy();
  });

  test("letting it go needs a reason, and words when it is something else", async () => {
    open();
    await press(await letGo());
    const asked = await dialog();
    expect(asked.getByText(/This cannot be undone/)).toBeTruthy();
    const yes = asked.getByRole("button", { name: "Yes, let it go without payment" });
    await press(yes);
    expect(asked.getByText("Choose a reason.")).toBeTruthy();
    await press(asked.getByRole("radio", { name: "Something else" }));
    await press(yes);
    expect(asked.getByRole("alert").textContent).toBe("Say why in a few words.");
    expect(answer).not.toHaveBeenCalled();
    type("Say why in a few words", " She paid at the shop ");
    await press(yes);
    expect(answer.mock.calls[0]?.[0].answer).toEqual({
      kind: "waive",
      reason: "OTHER",
      note: "She paid at the shop",
    });
  });

  test("words the server misses are asked for at their field", async () => {
    answer.mockRejectedValue(refused(422, "reason_required"));
    open();
    await press(await letGo());
    const asked = await dialog();
    await press(asked.getByRole("radio", { name: "Agreed with the buyer" }));
    await press(asked.getByRole("button", { name: "Yes, let it go without payment" }));
    expect(asked.getByLabelText(/Anything to add/).getAttribute("aria-invalid")).toBe("true");
    expect(asked.getByRole("alert").textContent).toBe("Say why in a few words.");
  });

  test("no reply is shown as unknown, and asking again sends the same thing", async () => {
    answer.mockRejectedValueOnce(lost());
    open();
    await press(await received());
    const asked = await dialog();
    await press(asked.getByRole("button", { name: "Yes, I have the money" }));
    expect(asked.getByText("We do not know if this was saved")).toBeTruthy();
    expect(screen.queryByText(/is confirmed$/)).toBeNull();
    await press(asked.getByRole("button", { name: "Check again" }));
    const [first, second] = answer.mock.calls;
    expect(second).toEqual(first);
    expect(first?.[1]).toBeTruthy();
    expect(await screen.findByText(/is confirmed$/)).toBeTruthy();
  });

  test("going back without a reply asks the server what is true", async () => {
    answer.mockRejectedValueOnce(lost());
    open();
    await press(await received());
    const asked = await dialog();
    await press(asked.getByRole("button", { name: "Yes, I have the money" }));
    const before = load.mock.calls.length;
    await press(asked.getByRole("button", { name: "Close" }));
    expect(load.mock.calls.length).toBe(before + 1);
  });

  test("a refusal stays in the question, with its reference", async () => {
    answer.mockRejectedValue(refused(400, unheardOf("odd"), { reference: "E7K4MQ29" }));
    open();
    await press(await received());
    const asked = await dialog();
    await press(asked.getByRole("button", { name: "Yes, I have the money" }));
    expect(asked.getByText(/E7K4.MQ29/)).toBeTruthy();
  });

  test("without a network nothing can be answered, and it says so", async () => {
    open({ online: false });
    expect((await received()).hasAttribute("disabled")).toBe(true);
    expect(screen.getByText(/You need a network to answer/)).toBeTruthy();
  });
});

describe("when something was faster", () => {
  const giveAnswer = async () => {
    open();
    await press(await received());
    await press((await dialog()).getByRole("button", { name: "Yes, I have the money" }));
  };

  test("says who answered first, what they said, and that this answer was not saved", async () => {
    answer.mockRejectedValue(refused(409, "stale_version"));
    inClash.mockReturnValue(confirmed({ parcelId: "p1", recipientName: "Peter Kiprono" }));
    await giveAnswer();
    const news = await screen.findByText("This was already answered");
    expect(
      screen.getByText(/Someone in your team confirmed it today.*Your answer was not saved/),
    ).toBeTruthy();
    await waitFor(() => expect(document.activeElement?.contains(news)).toBe(true));
    expect(load.mock.calls.length).toBeGreaterThan(1);
  });

  test("a buyer who says paid meanwhile is not taken for an answer", async () => {
    answer.mockRejectedValue(refused(409, "stale_version"));
    inClash.mockReturnValue(claimed({ version: 3 }));
    await giveAnswer();
    expect(await screen.findByText("This has just changed")).toBeTruthy();
    expect(screen.getByText(/Peter Kiprono now says KES.3,500 is paid/)).toBeTruthy();
    expect(screen.queryByText("This was already answered")).toBeNull();
  });
});

describe("the other states", () => {
  test("nothing to answer, with a till and without one", async () => {
    load.mockResolvedValue(page({ payments: [], hasTill: true }));
    open();
    expect(await screen.findByRole("heading", { name: /No pay on delivery/ })).toBeTruthy();
    expect(screen.getByRole("link", { name: "Book a parcel" })).toBeTruthy();
    cleanup();
    load.mockResolvedValue(page({ payments: [], hasTill: false }));
    open();
    expect(await screen.findByRole("heading", { name: "Set your till first" })).toBeTruthy();
    const way = screen.getByRole("link", { name: "Set the till" });
    expect(way.getAttribute("href")).toBe("/organisation/till");
    cleanup();
    open({ tillHref: null });
    expect(await screen.findByText(/An administrator of your organisation/)).toBeTruthy();
    expect(screen.queryByRole("link")).toBeNull();
  });

  test("loading, an error to quote, no permission and an old list", async () => {
    load.mockReturnValueOnce(new Promise(() => undefined));
    load.mockReturnValueOnce(new Promise(() => undefined));
    open();
    expect(screen.getAllByRole("status")[0]?.textContent).toContain("Loading payments");
    cleanup();
    load.mockRejectedValue(refused(500, "internal_error", { reference: "E7K4MQ29" }));
    open();
    expect(await screen.findByText(/E7K4.MQ29/)).toBeTruthy();
    cleanup();
    load.mockRejectedValue(refused(403, "missing_permission", { givenByRole: "seller_admin" }));
    open();
    expect(await screen.findByText(/It comes with the role Seller administrator/)).toBeTruthy();
    cleanup();
    load.mockResolvedValue(page({ asOf: Date.now() - 3 * 60 * MINUTE }));
    open();
    expect(await screen.findByText(/This is 3 hours old/)).toBeTruthy();
  });
});

describe("the adapter", () => {
  const signal = new AbortController().signal;
  const item = (id: string, status: string, more: object = {}) => ({
    parcel_id: id,
    version: 1,
    status,
    tracking_number: "4820552819063",
    recipient_name: "Peter Kiprono",
    amount: "3500.00",
    currency: "KES",
    payee_till: "000012",
    created_at: "2026-12-20T07:00:00Z",
    claimed_at: null,
    recipient_told_at: null,
    ...more,
  });
  type Query = { status: string[]; limit: number; cursor: string | null };
  const stored = (count: number, status: string) =>
    Array.from({ length: count }, (_, n) => item(`${status}-${n}`, status));

  /** Pages through what it holds, as the server does, one status question at a time. */
  function server(held: readonly ReturnType<typeof item>[]) {
    const payments = vi.fn(async ({ status, limit, cursor }: Query) => {
      const from = Number(cursor ?? 0);
      const own = held.filter((one) => status.includes(one.status));
      const next = from + limit;
      return {
        as_of: "2026-12-24T11:12:00Z",
        items: own.slice(from, next),
        next_cursor: next < own.length ? String(next) : null,
      };
    });
    const till = vi.fn(async () => ({ pay_on_delivery_available: false }));
    return { payments, till };
  }
  const reader = { personId: "me", seesTill: true };
  const portOf = (api: object, who = reader) => payOnDeliveryAdapter(api as ApiClient, who);

  async function readAll(port: PayOnDeliveryPort) {
    const read: string[][] = [];
    let cursor: string | null = null;
    do {
      const answered: PaymentPage = await port.load(cursor, signal);
      read.push(answered.payments.map(({ parcelId }) => parcelId));
      cursor = answered.nextCursor;
    } while (cursor !== null);
    return read;
  }

  test("turns the server's lists into one, in order, with nothing lost between pages", async () => {
    const held = [...stored(4, "WAIVED"), ...stored(30, "CLAIMED_PAID"), ...stored(10, "EXPECTED")];
    const pages = await readAll(portOf(server(held)));
    expect(pages.map(({ length }) => length)).toEqual([25, 19]);
    const ids = pages.flat();
    expect(new Set(ids).size).toBe(44);
    expect(ids.map((id) => id.split("-")[0])).toEqual([
      ...Array<string>(30).fill("CLAIMED_PAID"),
      ...Array<string>(10).fill("EXPECTED"),
      ...Array<string>(4).fill("WAIVED"),
    ]);
  });

  test("a page that is exactly full does not lead to an empty one", async () => {
    expect(await readAll(portOf(server(stored(25, "CLAIMED_PAID"))))).toHaveLength(1);
    const more = [...stored(25, "CLAIMED_PAID"), ...stored(1, "CONFIRMED")];
    expect((await readAll(portOf(server(more)))).map(({ length }) => length)).toEqual([25, 1]);
  });

  test("asks about the till only when there is nothing to show", async () => {
    const empty = server([]);
    expect((await portOf(empty).load(null, signal)).hasTill).toBe(false);
    const full = server(stored(1, "EXPECTED"));
    expect((await portOf(full).load(null, signal)).hasTill).toBeNull();
    expect(full.till).not.toHaveBeenCalled();
  });

  test("tells this person from a colleague, and leaves the till to whoever may see it", async () => {
    const at = "2026-12-24T11:00:00Z";
    const held = [
      item("a", "CONFIRMED", { confirmed_at: at, confirmed_by: "me" }),
      item("b", "DISPUTED", { disputed_at: at, disputed_by: "other" }),
    ];
    const read = async (who = reader) =>
      (await portOf(server(held), who).load(null, signal)).payments;
    expect((await read()).map(({ answer: given }) => given?.by)).toEqual(["you", "colleague"]);
    expect((await read())[0]?.till).toEqual({ number: "000012" });
    const staff = await read({ ...reader, seesTill: false });
    expect(staff[0]?.till).toEqual({ endsIn: "12" });
    expect(JSON.stringify(staff)).not.toContain("000012");
  });

  test("the time stands still only while the claim has no answer", async () => {
    const told = { recipient_told_at: "2026-12-24T11:00:00Z" };
    const held = [item("a", "CLAIMED_PAID", told), item("b", "WAIVED", told)];
    const { payments } = await portOf(server(held)).load(null, signal);
    expect(payments.map(({ pausedSince }) => pausedSince !== null)).toEqual([true, false]);
  });

  test("each answer goes to its own address with the version and the key", async () => {
    const answered = vi.fn(async () => ({
      version: 3,
      status: "WAIVED",
      waived_at: "2026-12-24T11:00:00Z",
    }));
    const port = portOf({
      confirmPayment: answered,
      disputePayment: answered,
      waivePayment: answered,
    });
    const to = { parcelId: "p1", version: 2 };
    await port.answer({ ...to, answer: { kind: "confirm" } }, "key-1");
    await port.answer({ ...to, answer: { kind: "dispute" } }, "key-2");
    const waive = { kind: "waive", reason: "OTHER", note: "why" } as const;
    expect(await port.answer({ ...to, answer: waive }, "key-3")).toEqual({
      version: 3,
      status: "WAIVED",
      at: Date.parse("2026-12-24T11:00:00Z"),
    });
    expect(answered.mock.calls).toEqual([
      ["p1", { version: 2 }, "key-1"],
      ["p1", { version: 2 }, "key-2"],
      ["p1", { version: 2, reason: "OTHER", note: "why" }, "key-3"],
    ]);
  });

  test("reads the newest copy from a clash, and nothing from one it cannot read", () => {
    const clash = { version: 5, saved_at: null, saved_by: null };
    const port = portOf({});
    const values = item("a", "CLAIMED_PAID");
    expect(port.inClash({ ...unreachable(), clash: { ...clash, values } })).toMatchObject({
      version: 5,
      status: "CLAIMED_PAID",
    });
    expect(port.inClash({ ...unreachable(), clash: { ...clash, values: {} } })).toBeNull();
    expect(port.inClash(unreachable())).toBeNull();
  });
});
