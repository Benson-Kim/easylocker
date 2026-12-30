// @vitest-environment happy-dom
import { cleanup, screen, waitFor, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { unreachable } from "../../lib/api/problem";
import { button, lost, press, refused, setScreen, showPage, type } from "../../lib/testing/page";
import { tillAdapter } from "./adapter";
import type { Till, TillPort } from "./port";
import { TillForm } from "./TillForm";
import { TillSection } from "./TillSection";
import type { TillFormOptions } from "./useTillForm";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const none: Till = { asOf: Date.now(), version: 0, number: null, changedAt: null };
const old: Till = { ...none, version: 4, number: "000000", changedAt: Date.now() - 86_400_000 };

const read = vi.fn<TillPort["read"]>();
const set = vi.fn<TillPort["set"]>();
const inClash = vi.fn<TillPort["inClash"]>();
const port = { read, set, inClash };
const open = (more: Partial<TillFormOptions> = {}) =>
  showPage(
    createElement(TillForm, {
      port,
      online: true,
      organisationName: "Njeri Fabrics",
      signInHref: "/sign-in?next=%2Forganisation%2Ftill",
      bookHref: "/book",
      ...more,
    }),
  );
const field = () => screen.findByLabelText<HTMLInputElement>(/till number$/i);
const dialog = async () => within(await screen.findByRole("dialog"));

/** Types a number, saves it and says yes. */
async function change(number = "111111") {
  await field();
  type(/till number$/i, number);
  await press(button("Save the till"));
  await press((await dialog()).getByRole("button", { name: `Yes, use ${number}` }));
}

beforeEach(() => {
  read.mockReset().mockResolvedValue(old);
  set
    .mockReset()
    .mockImplementation(async ({ version, number }) => ({ ...old, version: version + 1, number }));
  inClash.mockReset().mockReturnValue(null);
  window.localStorage.clear();
  window.sessionStorage.clear();
  setScreen("phone");
});
afterEach(cleanup);

describe("setting the till", () => {
  test("says whose money it is, that nobody checked it, what keeps the old one and who is told", async () => {
    open();
    await field();
    expect(screen.getByText("Your buyers’ money goes to this till")).toBeTruthy();
    expect(screen.getByText(/We do not check the number/)).toBeTruthy();
    expect(screen.getByText(/Parcels already booked keep the till/)).toBeTruthy();
    expect(screen.getByText(/Every administrator of your organisation is told/)).toBeTruthy();
    expect(screen.getByText("Njeri Fabrics")).toBeTruthy();
  });

  test("shows both numbers and asks before it is sent, with the version that was read", async () => {
    open();
    await field();
    type(/till number$/i, " 111 111 ");
    await press(button("Save the till"));
    const asked = await dialog();
    expect(asked.getByText("000000")).toBeTruthy();
    expect(asked.getByText(/Parcels already booked keep the old one/)).toBeTruthy();
    expect(set).not.toHaveBeenCalled();
    await press(asked.getByRole("button", { name: "Yes, use 111 111" }));
    expect(set).toHaveBeenCalledWith({ version: 4, number: "111 111" }, expect.any(String));
    const title = await screen.findByRole("heading", { name: "Your till is saved" });
    expect(document.activeElement).toBe(title);
    expect(screen.getByText("We have not checked this number.")).toBeTruthy();
  });

  test("the first till is sent with version 0", async () => {
    read.mockResolvedValue(none);
    open();
    await change();
    expect(set.mock.calls[0]?.[0]).toEqual({ version: 0, number: "111111" });
  });

  test("an empty field is asked for, and nothing is sent", async () => {
    open();
    await field();
    await press(button("Save the till"));
    expect(screen.getByText("Type your till number.")).toBeTruthy();
    expect(document.activeElement).toBe(await field());
    expect(screen.queryByRole("dialog")).toBeNull();
  });

  test("a number the server does not take is marked at its field", async () => {
    set.mockRejectedValue(refused(422, "invalid_till"));
    open();
    await change("0123");
    expect(await screen.findByText(/does not look like a till number/)).toBeTruthy();
    await waitFor(async () => expect(document.activeElement).toBe(await field()));
    expect((await field()).value).toBe("0123");
  });

  test("an old sign-in leads to sign-in and back, and says that nothing changed", async () => {
    set.mockRejectedValue(refused(403, "proof_needed"));
    open();
    await change();
    const news = await screen.findByText("Sign in again first");
    expect(screen.getByText(/Your till has not changed/)).toBeTruthy();
    const way = screen.getByRole("link", { name: "Sign in again" });
    expect(way.getAttribute("href")).toBe("/sign-in?next=%2Forganisation%2Ftill");
    await waitFor(() => expect(document.activeElement?.contains(news)).toBe(true));
  });

  test("a till changed by someone else is shown, and only a new yes replaces it", async () => {
    set.mockRejectedValueOnce(refused(409, "stale_version"));
    inClash.mockReturnValue({ ...old, version: 7, number: "222222", changedAt: Date.now() });
    open();
    await change();
    expect(await screen.findByText(/It is now 222222, saved/)).toBeTruthy();
    expect((await field()).value).toBe("111111");
    expect(set).toHaveBeenCalledTimes(1);
    await press(button("Save the till"));
    const asked = await dialog();
    expect(asked.getByText("222222")).toBeTruthy();
    await press(asked.getByRole("button", { name: "Yes, use 111111" }));
    expect(set.mock.calls[1]?.[0]).toEqual({ version: 7, number: "111111" });
  });

  test("no reply is unknown, and checking again sends the same thing with the same key", async () => {
    set.mockRejectedValueOnce(lost());
    open();
    await change();
    const asked = await dialog();
    expect(asked.getByText("We do not know if this was saved")).toBeTruthy();
    await press(asked.getByRole("button", { name: "Check again" }));
    expect(set.mock.calls[1]).toEqual(set.mock.calls[0]);
    expect(await screen.findByRole("heading", { name: "Your till is saved" })).toBeTruthy();
  });

  test("without a network it cannot be saved, and says so", async () => {
    open({ online: false });
    await field();
    expect(button("Save the till").hasAttribute("disabled")).toBe(true);
    expect(screen.getByText("You need a network to change the till.")).toBeTruthy();
  });

  test("the number is never kept on the device, in the address or in a log", async () => {
    const logs = (["log", "info", "warn", "error"] as const).map((name) =>
      vi.spyOn(console, name).mockImplementation(() => undefined),
    );
    set.mockRejectedValueOnce(refused(403, "proof_needed"));
    open();
    await change();
    await screen.findByText("Sign in again first");
    await change("333333");
    await screen.findByRole("heading", { name: "Your till is saved" });
    const kept = JSON.stringify([
      { ...window.localStorage },
      { ...window.sessionStorage },
      document.cookie,
      window.location.href,
      logs.flatMap((log) => log.mock.calls),
    ]);
    for (const number of ["000000", "111111", "333333"]) expect(kept).not.toContain(number);
    logs.forEach((log) => log.mockRestore());
  });
});

describe("the till on the page of the organisation", () => {
  const openSection = () => showPage(createElement(TillSection, { port }));

  test("shows the whole number, says it is not checked, and leads to the form", async () => {
    openSection();
    expect(await screen.findByText("000000")).toBeTruthy();
    expect(screen.getByText("We have not checked this number.")).toBeTruthy();
    const way = screen.getByRole("link", { name: "Change the till" });
    expect(way.getAttribute("href")).toBe("/organisation/till");
  });

  test("with none it says what does not work, and a failure can be tried again", async () => {
    read.mockResolvedValue(none);
    openSection();
    expect(await screen.findByText(/You have no till yet/)).toBeTruthy();
    expect(screen.getByRole("link", { name: "Set the till" })).toBeTruthy();
    cleanup();
    read.mockRejectedValue(refused(500, "internal_error", { reference: "E7K4MQ29" }));
    openSection();
    expect(await screen.findByText(/E7K4.MQ29/)).toBeTruthy();
    read.mockResolvedValue(old);
    await press(button("Try again"));
    expect(await screen.findByText("000000")).toBeTruthy();
  });
});

test("the adapter sends the number and the version, and reads the newer one from a clash", async () => {
  const view = {
    as_of: "2026-12-24T11:12:00Z",
    version: 5,
    till: "111111",
    changed_at: "2026-12-24T11:10:00Z",
    pay_on_delivery_available: true,
  };
  const setTill = vi.fn(async () => view);
  const adapter = tillAdapter({ setTill } as unknown as ApiClient);
  expect(await adapter.set({ version: 4, number: "111111" }, "key")).toMatchObject({ version: 5 });
  expect(setTill).toHaveBeenCalledWith({ version: 4, till: "111111" }, "key");
  const clash = { version: 9, saved_at: null, saved_by: null, values: { ...view, version: 9 } };
  expect(adapter.inClash({ ...unreachable(), clash })).toMatchObject({
    version: 9,
    number: "111111",
    changedAt: Date.parse(view.changed_at),
  });
  expect(adapter.inClash(unreachable())).toBeNull();
});
