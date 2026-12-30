// @vitest-environment happy-dom
import { cleanup, screen, waitFor } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { createTimeFormat } from "../../lib/format/values";
import { createTranslator } from "../../lib/i18n/translate";
import { button, lost, NOW, press, refused, setScreen, showPage } from "../../lib/testing/page";
import { notificationRow } from "./model";
import { Notifications } from "./Notifications";
import {
  NOTIFICATION_KINDS,
  type NotificationPage,
  type NotificationsPort,
  type SellerNotification,
} from "./port";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const one = (more: Partial<SellerNotification> = {}): SellerNotification => ({
  id: "n1",
  kind: "PAYMENT_CLAIMED",
  at: NOW,
  isRead: false,
  parcelId: "p1",
  trackingNumber: "4821709355128",
  recipientName: "Peter Kiprono",
  place: null,
  amount: { minor: 350_000, currency: "KES" },
  pickupDeadline: null,
  ...more,
});
const page = (more: Partial<NotificationPage> = {}): NotificationPage => ({
  asOf: Date.now(),
  notifications: [one()],
  unread: 1,
  nextCursor: null,
  ...more,
});
const port = {
  load: vi.fn<NotificationsPort["load"]>(),
  markAllRead: vi.fn<NotificationsPort["markAllRead"]>(),
};
const open = (online = true) => showPage(createElement(Notifications, { port, online }));

beforeEach(() => {
  vi.resetAllMocks();
  port.load.mockResolvedValue(page());
  port.markAllRead.mockResolvedValue({});
  setScreen("phone");
});
afterEach(cleanup);

test("every kind has words, also when the server leaves the details out", () => {
  const words = createTranslator("en");
  const format = createTimeFormat("en", "Africa/Nairobi");
  for (const kind of NOTIFICATION_KINDS) {
    const row = notificationRow(one({ kind, amount: null }), NOW, words, format);
    expect(row.title, kind).toBeTruthy();
    expect(row.text, kind).not.toMatch(/null|undefined|\{/);
  }
});

test("a new one says so in words", async () => {
  open();
  const link = await screen.findByRole("link", { name: /Payment to confirm \(new\)/ });
  expect(link.textContent).toMatch(/Peter Kiprono says KES.3,500 is paid/);
  expect(screen.getByText("1 new")).toBeTruthy();
});

test("marking as read stops at what is on screen, and is retried with the same key", async () => {
  const shown = page();
  port.load.mockResolvedValue(shown);
  port.markAllRead.mockRejectedValueOnce(lost());
  open();
  await press(await screen.findByRole("button", { name: "Mark all as read" }));
  expect(port.markAllRead.mock.calls[0]?.[0]).toEqual({ until: shown.asOf });
  port.load.mockResolvedValue(page({ notifications: [one({ isRead: true })], unread: 0 }));
  await press(await screen.findByRole("button", { name: "Check again" }));
  expect(port.markAllRead.mock.calls[1]).toEqual(port.markAllRead.mock.calls[0]);
  await waitFor(() => expect(screen.queryByText("1 new")).toBeNull());
  expect(screen.getAllByRole("status")[0]?.textContent).toContain("Everything is marked as read.");
  expect(document.activeElement).toBe(screen.getByRole("heading", { level: 1 }));
});

test("says it is loading", () => {
  port.load.mockReturnValue(new Promise(() => undefined));
  open();
  expect(screen.getByRole("status").textContent).toContain("Loading your notifications");
});

test("empty, failed and unreachable are told apart", async () => {
  port.load.mockResolvedValue(page({ notifications: [], unread: 0 }));
  open();
  expect(await screen.findByRole("heading", { name: "Nothing new" })).toBeTruthy();
  cleanup();
  port.load.mockRejectedValue(refused(500, "internal_error", { reference: "E7K4MQ29" }));
  open();
  expect(await screen.findByText(/E7K4.MQ29/)).toBeTruthy();
  cleanup();
  port.load.mockRejectedValue(lost());
  open();
  expect(await screen.findByText("We could not reach our system")).toBeTruthy();
});

test("without a network nothing is marked, and an old list says how old", async () => {
  open(false);
  expect(await screen.findByText("These are the notifications we last saw.")).toBeTruthy();
  expect(button("Mark all as read")).toHaveProperty("disabled", true);
  cleanup();
  port.load.mockResolvedValue(page({ asOf: Date.now() - 6 * 60 * 60_000 }));
  open();
  expect(await screen.findByText(/This is 6 hours old/)).toBeTruthy();
});

test("a payment to confirm leads to where it is answered, and the rest to their parcel", async () => {
  port.load.mockResolvedValue(
    page({ notifications: [one(), one({ id: "n2", kind: "RETURNING", isRead: true })] }),
  );
  open();
  const claim = await screen.findByRole("link", { name: /Payment to confirm/ });
  expect(claim.getAttribute("href")).toBe("/pay-on-delivery");
  const [, other] = screen.getAllByRole("link");
  expect(other?.getAttribute("href")).toBe("/parcels/p1");
});
