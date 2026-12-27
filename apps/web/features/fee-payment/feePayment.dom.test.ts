// @vitest-environment happy-dom
import { act, cleanup, render, screen, waitFor, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { createTimeFormat, type Money } from "../../lib/format/values";
import "../../lib/i18n/money";
import { createTranslator } from "../../lib/i18n/translate";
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
} from "../../lib/testing/page";
import { sampleMethods, sampleOffer, samplePayment } from "../demo/sampleFees";
import { methodsIn, newer, phaseOf, resultFacts, resultWords, waitBeforeLook } from "./model";
import { PayFee } from "./PayFee";
import type { FeePayment, FeePaymentPort, Method, Offer, Purpose } from "./port";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const kes = (shillings: number): Money => ({ minor: shillings * 100, currency: "KES" });
const due: Purpose = { kind: "due" };
const offer = vi.fn<FeePaymentPort["offer"]>();
const start = vi.fn<FeePaymentPort["start"]>();
const read = vi.fn<FeePaymentPort["read"]>();
const fresh = (more: Partial<Offer> = {}) => sampleOffer(due, { asOf: Date.now(), ...more });
const payment = (more: Partial<FeePayment> = {}) =>
  samplePayment("mpesa", { asOf: Date.now(), startedAt: Date.now(), ...more });
const open = (online = true) =>
  showPage(createElement(PayFee, { port: { offer, start, read }, purpose: due, online }));
const heading = (name: string) => screen.findByRole("heading", { name });
const toPrompt = async () => {
  open();
  await press(await screen.findByRole("button", { name: "Next" }));
  return screen.findByRole("button", { name: "Send the prompt" });
};

beforeEach(() => {
  offer.mockReset().mockImplementation(() => Promise.resolve(fresh()));
  start.mockReset().mockResolvedValue(payment());
  read.mockReset().mockImplementation(() => Promise.resolve(payment()));
  setScreen("phone");
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

describe("choosing", () => {
  test("only what the server lists and this page knows is offered, and never coins", async () => {
    const [mpesa] = sampleMethods;
    const coins = { kind: "crypto", most: null } as unknown as Method;
    offer.mockResolvedValue(fresh({ methods: [coins, ...(mpesa ? [mpesa] : [])] }));
    open();
    await screen.findByRole("button", { name: "Next" });
    expect(screen.getAllByRole("radio")).toHaveLength(1);
    expect(screen.queryByText(/crypto|coin/i)).toBeNull();
  });

  test("a way that cannot carry the amount says so, and the next one is chosen", async () => {
    offer.mockResolvedValue(fresh({ total: kes(250_001) }));
    open();
    expect((await screen.findAllByText(/^Not for this amount: at most KES.250,000/)).length).toBe(
      2,
    );
    expect(screen.getByRole<HTMLInputElement>("radio", { name: /M-Pesa/ }).disabled).toBe(true);
    expect(screen.getByRole<HTMLInputElement>("radio", { name: /Bank/ }).checked).toBe(true);
    expect(methodsIn(fresh({ total: kes(250_000) })).some(({ isTooMuch }) => isTooMuch)).toBe(
      false,
    );
  });

  test("more than any way takes leads to a person, not to a button", async () => {
    offer.mockResolvedValue(
      fresh({ total: kes(999_999), methods: sampleMethods.filter(({ kind }) => kind !== "bank") }),
    );
    open();
    expect(await screen.findByText(/is more than any of these ways takes at once/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Next" })).toBeNull();
  });

  test("nothing owed is nothing to pay, and no way to pay says so", async () => {
    offer.mockResolvedValue(fresh({ total: kes(0), lines: [] }));
    open();
    expect(await screen.findByText("You owe us nothing")).toBeTruthy();
    cleanup();
    offer.mockResolvedValue(fresh({ methods: [] }));
    open();
    expect(await screen.findByText("You cannot pay online right now")).toBeTruthy();
  });

  test("an old amount has to be read again before it can be paid", async () => {
    offer.mockResolvedValue(fresh({ asOf: Date.now() - 3 * 60 * 60_000 }));
    open();
    expect(await screen.findByText(/^Refresh first/)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Next" })).toBeNull();
    offer.mockResolvedValue(fresh());
    await press(button("Refresh"));
    expect(await screen.findByRole("button", { name: "Next" })).toBeTruthy();
  });
});

describe("starting", () => {
  test("sends the amount that was on the screen, once, however often it is pressed", async () => {
    start.mockReturnValue(new Promise(() => undefined));
    const send = await toPrompt();
    expect(screen.getByText(/You type your M-Pesa PIN there, never here/)).toBeTruthy();
    expect(screen.queryByLabelText(/PIN/)).toBeNull();
    await press(send);
    await press(send);
    expect(start).toHaveBeenCalledTimes(1);
    expect(start.mock.calls[0]?.[0]).toEqual({
      purpose: due,
      amount: kes(1_500),
      method: "mpesa",
      way: "prompt",
      phone: "+254700000401",
    });
  });

  test("a number that is none is named at its field, and nothing is sent", async () => {
    const send = await toPrompt();
    type("Phone number that will pay", "0700 000");
    await press(send);
    expect(start).not.toHaveBeenCalled();
    expect(document.activeElement).toBe(field("Phone number that will pay"));
  });

  test("without an answer the same payment is asked about, and no other can be begun", async () => {
    start.mockRejectedValueOnce(lost());
    await press(await toPrompt());
    expect(await screen.findByText("We do not know if this payment has started")).toBeTruthy();
    expect(field("Phone number that will pay").disabled).toBe(true);
    expect(screen.queryByRole("button", { name: "How to pay" })).toBeNull();
    await press(button("Check again"));
    const keys = start.mock.calls.map(([, key]) => key);
    expect(keys[0]).toBe(keys[1]);
    expect(await heading("Check your phone")).toBeTruthy();
  });

  test("asking again is about the same payment, although the fee was read again and has changed", async () => {
    start.mockRejectedValueOnce(lost());
    const port = { offer, start, read };
    const page = (online: boolean) =>
      pageElement(createElement(PayFee, { port, purpose: due, online }));
    const { rerender } = render(page(true));
    await press(await screen.findByRole("button", { name: "Next" }));
    await press(await screen.findByRole("button", { name: "Send the prompt" }));
    await screen.findByText("We do not know if this payment has started");
    offer.mockResolvedValue(fresh({ total: kes(1_750) }));
    const reads = offer.mock.calls.length;
    rerender(page(false));
    rerender(page(true));
    await waitFor(() => expect(offer.mock.calls.length).toBeGreaterThan(reads));
    await press(button("Check again"));
    expect(start.mock.calls[1]).toEqual(start.mock.calls[0]);
  });

  test("an amount that changed meanwhile is shown, old and new, before anything is paid", async () => {
    start.mockRejectedValueOnce(refused(409, "amount_changed"));
    const send = await toPrompt();
    offer.mockResolvedValue(fresh({ total: kes(1_750) }));
    await press(send);
    expect(
      await screen.findByText(/^The amount has changed from KES.1,500 to KES.1,750$/),
    ).toBeTruthy();
    await press(button("Send the prompt"));
    expect(start.mock.calls[1]?.[0]).toMatchObject({ amount: kes(1_750) });
    expect(start.mock.calls[1]?.[1]).not.toBe(start.mock.calls[0]?.[1]);
  });

  test("a payment begun in another tab is shown instead of a second one", async () => {
    start.mockRejectedValueOnce(refused(409, "payment_in_progress"));
    const send = await toPrompt();
    offer.mockResolvedValue(fresh({ unfinished: payment({ status: "UNKNOWN" }) }));
    await press(send);
    expect(await screen.findByText("Do not pay again.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: /Send the prompt|Pay again/ })).toBeNull();
  });

  test("Back leads from a way to pay to the choice", async () => {
    await toPrompt();
    await press(button("How to pay"));
    expect(await screen.findByText("How do you want to pay?")).toBeTruthy();
  });
});

describe("what became of it", () => {
  const show = async (more: Partial<FeePayment>) => {
    offer.mockResolvedValue(fresh({ unfinished: payment(more) }));
    open();
    await screen.findByRole("heading", { level: 1, name: "Pay with M-Pesa" });
  };

  test("a page opened again shows the payment that is still open", async () => {
    await show({});
    expect(await heading("Check your phone")).toBeTruthy();
    expect(screen.queryByText("How do you want to pay?")).toBeNull();
  });

  test("a status nobody knows promises nothing, and is never called paid or failed", async () => {
    expect(phaseOf("PAID_MAYBE")).toBe("checking");
    expect(phaseOf("constructor")).toBe("checking");
    await show({ status: "PAID_MAYBE" });
    expect(screen.getByText("Do not pay again.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Pay again" })).toBeNull();
    expect(screen.queryByText("Your payment arrived")).toBeNull();
  });

  test("while a prompt is out, typing our number is explained before it is shown", async () => {
    await show({});
    expect(screen.queryByText("000000")).toBeNull();
    await press(button("No prompt came"));
    const box = within(await screen.findByRole("dialog"));
    expect(box.getByText(/you pay twice/)).toBeTruthy();
    await press(box.getByRole("button", { name: "Show me the number" }));
    expect(await screen.findByText("000000")).toBeTruthy();
    expect(screen.getAllByText(/you pay twice/).length).toBeGreaterThan(0);
    expect(start).not.toHaveBeenCalled();
  });

  test("money sent by hand can come late, so paying again is said to cost twice", () => {
    const { t, plural } = createTranslator("en");
    const words = (more: Partial<FeePayment>) =>
      resultWords(payment(more), { t, plural }).paragraphs.join(" ");
    expect(words({ status: "EXPIRED", way: "typed" })).toMatch(/you may pay twice/);
    expect(words({ status: "CANCELLED", way: "typed" })).toMatch(/you may pay twice/);
    expect(words({ status: "EXPIRED" })).toMatch(/No money moved. You can pay again/);
    expect(words({ status: "UNKNOWN", received: kes(1_000) })).toMatch(
      /We got KES.1,000, and asked for KES.1,500/,
    );
  });

  test("after money sent by hand, paying again is neither first nor the main button", async () => {
    await show({ status: "EXPIRED", way: "typed" });
    const toMoney = await screen.findByRole("link", { name: "Go to Money" });
    const again = button("Pay again");
    expect(toMoney.compareDocumentPosition(again)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
    expect(again.className).not.toContain("primary");
  });

  test("a time of ending is never made up", () => {
    const { t, plural } = createTranslator("en");
    const moment = { now: NOW, format: createTimeFormat("en", "Africa/Nairobi") };
    const facts = resultFacts(samplePayment("mpesa", { status: "PAID", endedAt: null }), moment, {
      t,
      plural,
    });
    expect(facts.map(({ label }) => label)).not.toContain("Arrived");
  });

  test("Pay again starts from the choice, with a payment of its own", async () => {
    await show({ status: "FAILED", reason: "NO_FUNDS", endedAt: Date.now() });
    await press(button("Pay again"));
    expect(await screen.findByText("How do you want to pay?")).toBeTruthy();
    await waitFor(() => expect(offer.mock.calls.length).toBeGreaterThan(2));
  });
});

describe("looking again", () => {
  const watch = async (online = true) => {
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] });
    offer.mockResolvedValue(fresh({ unfinished: payment() }));
    open(online);
    await act(async () => {
      await vi.advanceTimersByTimeAsync(0);
    });
    expect(screen.getByRole("heading", { name: "Check your phone" })).toBeTruthy();
  };
  const pass = (seconds: number) =>
    act(async () => {
      await vi.advanceTimersByTimeAsync(seconds * 1_000);
    });

  test("the page finds out by itself, says so without taking the focus, and then stops", async () => {
    await watch();
    const before = document.activeElement;
    await pass(3);
    expect(read).toHaveBeenCalledTimes(1);
    read.mockResolvedValue(
      payment({ status: "PAID", asOf: Date.now() + 1, endedAt: Date.now(), receipt: "SAMPLE1" }),
    );
    await pass(5);
    expect(screen.getByRole("heading", { name: "Your payment arrived" })).toBeTruthy();
    expect(document.activeElement).toBe(before);
    const said = screen.getAllByRole("status").map(({ textContent }) => textContent);
    expect(said).toContain("Your payment arrived");
    await pass(600);
    expect(read).toHaveBeenCalledTimes(2);
  });

  test("a check that fails is no failed payment, and is tried again", async () => {
    await watch();
    read.mockRejectedValueOnce(lost());
    await pass(3);
    expect(screen.getByText(/^We could not check just now. Do not pay again/)).toBeTruthy();
    expect(screen.queryByText("The payment did not go through")).toBeNull();
    await pass(5);
    expect(read).toHaveBeenCalledTimes(2);
  });

  test("without a network nothing is asked", async () => {
    await watch(false);
    await pass(120);
    expect(read).not.toHaveBeenCalled();
  });

  test("a prompt is watched closely at first and a transfer slowly", () => {
    const prompt = payment();
    expect(waitBeforeLook(prompt, 0)).toBeLessThan(5_000);
    expect(waitBeforeLook(prompt, 50)).toBe(30_000);
    expect(waitBeforeLook(payment({ way: "typed" }), 0)).toBe(60_000);
  });

  test("an answer that was overtaken takes nothing back", () => {
    const paid = payment({ status: "PAID", asOf: 100 });
    expect(newer(paid, payment({ status: "PENDING", asOf: 200 }))).toBe(paid);
    expect(newer(paid, payment({ status: "REFUNDED", asOf: 50 }))).toBe(paid);
    const refundedLater = payment({ status: "REFUNDED", asOf: 200 });
    expect(newer(paid, refundedLater)).toBe(refundedLater);
  });
});
