// @vitest-environment happy-dom
import { cleanup, screen, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import { createTimeFormat, formatMonth, type Money } from "../../lib/format/values";
import "../../lib/i18n/money";
import { createTranslator } from "../../lib/i18n/translate";
import { button, field, lost, NOW, press, setScreen, showPage, type } from "../../lib/testing/page";
import { Balance } from "./Balance";
import { entryRow, refundRow, statementRow, statementState, topUpAmount } from "./model";
import type { BalanceEntry, BalancePage, MoneyPort, Refund, Statement } from "./port";
import { Statements } from "./Statements";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));
const save = vi.hoisted(() => vi.fn());
vi.mock("../../lib/saveFile", () => ({ saveFile: save }));

const kes = (shillings: number): Money => ({ minor: shillings * 100, currency: "KES" });
const format = createTimeFormat("en", "Africa/Nairobi");
const words = createTranslator("en");
const moment = { now: NOW, format };
const rules = { least: kes(10), most: kes(250_000), suggested: [kes(500), kes(1_500)] };

const entry = (more: Partial<BalanceEntry> = {}): BalanceEntry => ({
  id: "e1",
  kind: "TOP_UP",
  at: NOW,
  amount: kes(500),
  direction: "in",
  method: "mpesa",
  parcel: null,
  status: "PAID",
  ...more,
});
const page = (more: Partial<BalancePage> = {}): BalancePage => ({
  asOf: Date.now(),
  nextCursor: null,
  balance: kes(1_240),
  due: null,
  blocked: null,
  topUp: rules,
  entries: [entry()],
  ...more,
});
const balance = vi.fn<MoneyPort["balance"]>();
const onTopUp = vi.fn();
const openBalance = () =>
  showPage(createElement(Balance, { port: { balance }, online: true, onTopUp }));

beforeEach(() => {
  vi.clearAllMocks();
  balance.mockReset().mockResolvedValue(page());
  setScreen("phone");
});
afterEach(cleanup);

describe("the balance", () => {
  test("only what is paid has a sign, because only that moved the balance", () => {
    expect(entryRow(entry(), moment, words).amount).toBe("+ KES\u00a0500");
    expect(entryRow(entry({ direction: "out", kind: "FEE" }), moment, words).amount).toBe(
      "− KES\u00a0500",
    );
    for (const status of ["PENDING", "UNKNOWN", "EXPIRED", "FAILED", "NEW_ONE"]) {
      const row = entryRow(entry({ status }), moment, words);
      expect(row.amount, status).toBe("KES\u00a0500");
      expect(row.note, status).toMatch(/[Nn]ot in your balance/);
    }
  });

  test("below zero reads as owed, and never as a balance", async () => {
    balance.mockResolvedValue(page({ balance: kes(-320), due: { parcels: 1, amount: kes(320) } }));
    openBalance();
    expect(await screen.findByText("You owe us")).toBeTruthy();
    expect(screen.getByText("KES 320")).toBeTruthy();
    expect(screen.queryByText("Your fee balance")).toBeNull();
    expect(screen.getByRole("link", { name: "Pay our fee" }).getAttribute("href")).toBe(
      "/money/pay",
    );
  });

  test("a payment that is not settled leads to itself and not to a new one", async () => {
    balance.mockResolvedValue(page({ entries: [entry({ status: "UNKNOWN" })] }));
    openBalance();
    expect(await screen.findByText(/Do not pay again/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "See this payment" })).toBeTruthy();
  });

  test("whoever must pay first hears what stops, what goes on and how much is missing", async () => {
    balance.mockResolvedValue(
      page({ balance: kes(120), blocked: { needed: kes(600), what: ["BOOKINGS"] } }),
    );
    openBalance();
    expect(await screen.findByText("Top up to go on booking")).toBeTruthy();
    expect(screen.getByText("New bookings")).toBeTruthy();
    expect(screen.queryByText("Returns you ask for")).toBeNull();
    expect(screen.getByText(/^Add at least KES.600/)).toBeTruthy();
    await press(button("Top up"));
    const box = within(await screen.findByRole("dialog"));
    expect(box.queryByText("KES 500")).toBeNull();
    expect(box.getByText("KES 1,500")).toBeTruthy();
  });

  test.each([
    ["1,500", { amount: kes(1_500) }],
    ["10", { amount: kes(10) }],
    ["250000", { amount: kes(250_000) }],
    ["1500.00", { amount: kes(1_500) }],
    ["", { problem: "empty" }],
    ["0", { problem: "tooLittle" }],
    ["9", { problem: "tooLittle" }],
    ["250001", { problem: "tooMuch" }],
    ["150.50", { problem: "whole" }],
    ["-500", { problem: "whole" }],
    ["99999999999999", { problem: "whole" }],
    ["five", { problem: "whole" }],
  ])("a top-up typed as %j", (typed, result) => {
    expect(topUpAmount(typed, rules)).toEqual(result);
  });

  test("a wrong amount is named at its field and goes nowhere", async () => {
    openBalance();
    await press(await screen.findByRole("button", { name: "Top up" }));
    const box = within(await screen.findByRole("dialog"));
    await press(box.getByRole("radio", { name: "Another amount" }));
    type("Amount in shillings", "5");
    await press(box.getByRole("button", { name: "Next: how to pay" }));
    expect(onTopUp).not.toHaveBeenCalled();
    expect(screen.getByText(/^The least you can add is KES.10/)).toBeTruthy();
    expect(document.activeElement).toBe(field("Amount in shillings"));
    type("Amount in shillings", "2,000");
    await press(box.getByRole("button", { name: "Next: how to pay" }));
    expect(onTopUp).toHaveBeenCalledWith(kes(2_000));
  });
});

describe("statements", () => {
  const statement = (more: Partial<Statement> = {}): Statement => ({
    id: "s1",
    month: "2026-12",
    isClosed: false,
    parcels: 0,
    fees: kes(0),
    topUps: kes(0),
    refunds: kes(0),
    invoice: null,
    ...more,
  });
  const refund = (more: Partial<Refund> = {}): Refund => ({
    id: "r1",
    at: NOW,
    reason: "LOST",
    trackingNumber: null,
    amount: kes(450),
    status: "PAID",
    phone: "+254700000401",
    ...more,
  });

  test("a month ends at midnight in Nairobi by the server's clock, and stays open until closed", () => {
    const december = statement();
    const lastSecond = Date.parse("2026-12-31T20:59:59Z");
    const midnight = Date.parse("2026-12-31T21:00:00Z");
    expect(statementState(december, lastSecond, format)).toBe("open");
    expect(statementState(december, midnight, format)).toBe("closing");
    expect(statementState({ ...december, isClosed: true }, midnight, format)).toBe("closed");
  });

  test("a month is named the same wherever its reader is", () => {
    expect(formatMonth("2027-01", "en")).toBe("January 2027");
    expect(formatMonth("2026-12", "sw")).toBe("Desemba 2026");
  });

  test("a cancelled invoice names the one that counts, and only that one can be downloaded", () => {
    const invoice = { number: "A-1", status: "VOID", replacedBy: "A-2" };
    const row = statementRow(statement({ invoice }), NOW, format, words);
    expect(row.invoice).toBe("A-1 is cancelled. A-2 takes its place");
    expect(row.canDownloadInvoice).toBe(true);
    const alone = { ...invoice, replacedBy: null };
    const cancelled = statementRow(statement({ invoice: alone }), NOW, format, words);
    expect(cancelled.invoice).toBe("A-1 is cancelled");
    expect(cancelled.canDownloadInvoice).toBe(false);
  });

  test("a closed month without fees needs no invoice, and does not promise one", () => {
    const said = (more: Partial<Statement>) =>
      statementRow(statement(more), NOW, format, words).invoice;
    expect(said({ isClosed: true })).toBe("None: no fees this month");
    expect(said({ isClosed: true, fees: kes(250) })).toBe("Not issued yet");
    expect(said({ isClosed: false })).toBe("Not issued yet");
  });

  test("money given back is not called sent before it is", () => {
    expect(refundRow(refund(), moment, words)).toMatchObject({
      status: "REFUNDED",
      note: "It went to 0700 000 401.",
    });
    expect(refundRow(refund({ status: "UNKNOWN" }), moment, words).note).toMatch(/no answer yet/);
    expect(refundRow(refund({ status: "FAILED" }), moment, words).note).toMatch(/still owe it/);
    expect(refundRow(refund({ phone: null }), moment, words).note).toMatch(/your fee balance/);
  });

  test("says that a statement is no tax invoice, and a failed download changes nothing", async () => {
    const file = vi.fn<MoneyPort["file"]>().mockRejectedValueOnce(lost());
    const november = statement({
      id: "s11",
      month: "2026-11",
      isClosed: true,
      invoice: { number: "A-1", status: "ISSUED", replacedBy: null },
    });
    const statements = vi.fn<MoneyPort["statements"]>().mockResolvedValue({
      asOf: Date.now(),
      nextCursor: null,
      statements: [november],
      refunds: [],
    });
    showPage(createElement(Statements, { port: { statements, file }, online: true }));
    expect(await screen.findByText(/^A statement is not a tax invoice/)).toBeTruthy();
    const invoice = button("Download the tax invoice of November 2026");
    await press(invoice);
    expect(await screen.findByText("The file did not come")).toBeTruthy();
    expect(save).not.toHaveBeenCalled();
    const found = new File(["x"], "a.pdf");
    file.mockResolvedValue(found);
    await press(invoice);
    expect(file).toHaveBeenLastCalledWith("s11", "invoice");
    expect(save.mock.calls[0]?.[0]).toBe(found);
    expect(screen.queryByText("The file did not come")).toBeNull();
  });
});
