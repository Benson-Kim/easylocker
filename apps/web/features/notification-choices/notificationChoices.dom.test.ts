// @vitest-environment happy-dom
import { cleanup, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { button, lost, press, refused, setScreen, showPage } from "../../lib/testing/page";
import { NotificationChoices } from "./NotificationChoices";
import type { Choices, NotificationChoices as Saved, NotificationChoicesPort } from "./port";

vi.mock("next/navigation", () => ({ useServerInsertedHTML: () => undefined }));

const both = { sms: true, email: true };
const choices: Choices = {
  PAYMENT_CLAIMED: both,
  DELIVERED: both,
  RETURNING: both,
  WAITING_LONG: both,
  CASE_CHANGED: both,
  BALANCE_LOW: both,
};
const saved = (more: Partial<Saved> = {}): Saved => ({
  asOf: Date.now(),
  version: 1,
  choices,
  phone: "+254700000401",
  email: "grace@example.com",
  ...more,
});
const read = vi.fn<NotificationChoicesPort["read"]>();
const save = vi.fn<NotificationChoicesPort["save"]>();
const theirs = saved({
  version: 2,
  choices: { ...choices, RETURNING: { sms: false, email: true } },
});
const open = () =>
  showPage(
    createElement(NotificationChoices, {
      port: { read, save, inClash: () => theirs },
      online: true,
    }),
  );
const box = (name: string) => screen.findByRole<HTMLInputElement>("checkbox", { name });

beforeEach(() => {
  read.mockReset().mockResolvedValue(saved());
  save
    .mockReset()
    .mockImplementation(({ choices: chosen }) =>
      Promise.resolve(saved({ version: 2, choices: chosen })),
    );
  setScreen("phone");
});
afterEach(cleanup);

test("the portal always shows everything, and a change is sent whole with its version", async () => {
  open();
  expect((await box("In the portal: A parcel is delivered")).disabled).toBe(true);
  await press(await box("SMS: A parcel is delivered"));
  await press(button("Save"));
  expect(save.mock.calls[0]?.[0]).toEqual({
    version: 1,
    choices: { ...choices, DELIVERED: { sms: false, email: true } },
  });
  expect(await screen.findByText("Your choices are saved.")).toBeTruthy();
});

test("a channel that leads nowhere cannot be chosen, and the page says why", async () => {
  read.mockResolvedValue(saved({ email: null }));
  open();
  const email = await box("Email: A parcel is delivered");
  expect(email.disabled).toBe(true);
  expect(email.checked).toBe(false);
  expect(screen.getByText(/We have no email for you/)).toBeTruthy();
});

test("turning off the one message that somebody waits for is warned about", async () => {
  open();
  await press(await box("SMS: A buyer says they paid me"));
  expect(screen.getByText(/A buyer waits for your answer/)).toBeTruthy();
});

test("a change from another device is taken over, and one's own is kept", async () => {
  save.mockRejectedValueOnce(refused(409, "stale_version"));
  open();
  await press(await box("SMS: A parcel is delivered"));
  await press(button("Save"));
  expect(await screen.findByText("You changed this on another device")).toBeTruthy();
  await press(button(/Reload and keep my choice/));
  expect((await box("SMS: A parcel is coming back")).checked).toBe(false);
  await press(button("Save"));
  expect(save.mock.calls[1]?.[0]).toEqual({
    version: 2,
    choices: { ...theirs.choices, DELIVERED: { sms: false, email: true } },
  });
});

test("without an answer nobody is told that it is saved", async () => {
  save.mockRejectedValueOnce(lost());
  open();
  await press(await box("SMS: A parcel is delivered"));
  await press(button("Save"));
  expect(await screen.findByText("We do not know if this was saved")).toBeTruthy();
  expect(screen.queryByText("Your choices are saved.")).toBeNull();
  expect(await box("SMS: A parcel is delivered")).toHaveProperty("disabled", true);
  await press(button("Check again"));
  expect(save.mock.calls[1]).toEqual(save.mock.calls[0]);
});
