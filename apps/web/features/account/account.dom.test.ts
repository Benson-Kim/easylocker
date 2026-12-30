// @vitest-environment happy-dom
import { cleanup, screen, within } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import {
  button,
  field,
  lost,
  press,
  refused,
  setScreen,
  showPage,
  type,
} from "../../lib/testing/page";
import type { Holdings } from "../shell/model";
import { AccountPage } from "./AccountPage";
import { accountAdapter } from "./adapter";
import { PasswordForm } from "./PasswordForm";
import type { Account, AccountPort } from "./port";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));

const account = (more: Partial<Account> = {}): Account => ({
  asOf: Date.now(),
  version: 0,
  name: "Grace Njeri",
  phone: "+254700000401",
  email: "grace@example.com",
  hasPassword: true,
  passwordChangedAt: null,
  signedInUntil: Date.parse("2026-12-31T11:12:00Z"),
  ...more,
});
const read = vi.fn<AccountPort["read"]>();
const setPassword = vi.fn<AccountPort["setPassword"]>();
const signOutEverywhere = vi.fn<AccountPort["signOutEverywhere"]>();
const port: AccountPort = { read, setPassword, signOutEverywhere };
const onSignedOut = vi.fn();
const nothing: Holdings = { drafts: 0, unfinished: 0, unanswered: 0 };

beforeEach(() => {
  vi.clearAllMocks();
  read.mockReset().mockResolvedValue(account());
  setPassword.mockReset().mockResolvedValue({});
  signOutEverywhere.mockReset().mockResolvedValue({});
  setScreen("phone");
});
afterEach(cleanup);

describe("my account", () => {
  const open = (holdings = nothing) =>
    showPage(
      createElement(AccountPage, {
        port,
        online: true,
        organisationName: "Njeri Fabrics",
        roles: ["seller_admin"],
        holdings: () => holdings,
        onSignedOut,
        invitations: null,
      }),
    );

  test("shows what the server knows, and offers nothing that it cannot do", async () => {
    open();
    expect(await screen.findByText("Grace Njeri")).toBeTruthy();
    expect(screen.getByText("0700 000 401")).toBeTruthy();
    expect(screen.getByText(/until 31 December, 14:12/)).toBeTruthy();
    expect(screen.queryByRole("textbox")).toBeNull();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    expect(screen.queryByText(/Last used/)).toBeNull();
  });

  test("a number that belonged to somebody else is thought of", async () => {
    open();
    expect(
      await screen.findByText(/This number belonged to somebody else before you/),
    ).toBeTruthy();
  });

  test("signing out everywhere asks first and names the drafts that go", async () => {
    open({ drafts: 2, unfinished: 1, unanswered: 1 });
    await press(await screen.findByRole("button", { name: "Sign out everywhere" }));
    const box = within(await screen.findByRole("dialog"));
    expect(box.getByText(/^2 bookings are saved only on this phone/)).toBeTruthy();
    expect(box.getByText(/Look in your parcels before you book it again/)).toBeTruthy();
    expect(signOutEverywhere).not.toHaveBeenCalled();
    await press(box.getByRole("button", { name: "Sign out everywhere and delete" }));
    expect(onSignedOut).toHaveBeenCalledTimes(1);
  });

  test("without an answer nothing is cleared, and the same request can be repeated", async () => {
    signOutEverywhere.mockRejectedValueOnce(lost());
    open();
    await press(await screen.findByRole("button", { name: "Sign out everywhere" }));
    const box = within(await screen.findByRole("dialog"));
    await press(box.getByRole("button", { name: "Sign out everywhere" }));
    expect(await screen.findByText("We do not know if this went through")).toBeTruthy();
    expect(onSignedOut).not.toHaveBeenCalled();
    await press(box.getByRole("button", { name: "Check again" }));
    const keys = signOutEverywhere.mock.calls.map(([, key]) => key);
    expect(keys[0]).toBe(keys[1]);
    expect(onSignedOut).toHaveBeenCalledTimes(1);
  });
});

describe("the password", () => {
  const LONG = "four short words here";
  const open = async (online = true) => {
    showPage(
      createElement(PasswordForm, {
        port,
        online,
        signInHref: "/sign-in?next=password",
        signInAfterHref: "/sign-in?next=account",
      }),
    );
    await screen.findByLabelText("New password");
  };

  test("needs the one of now, can be pasted, and tells a password manager what is what", async () => {
    await open();
    expect(field("Password now").autocomplete).toBe("current-password");
    expect(field("New password").autocomplete).toBe("new-password");
    expect(field("Email you sign in with").readOnly).toBe(true);
    type("New password", LONG);
    await press(button("Save the new password"));
    expect(setPassword).not.toHaveBeenCalled();
    expect(document.activeElement).toBe(field("Password now"));
  });

  test("once saved, says that every device is out and leads to signing in", async () => {
    await open();
    type("Password now", "old password here");
    type("New password", LONG);
    await press(button("Save the new password"));
    expect(setPassword.mock.calls[0]?.[0]).toEqual({
      email: "grace@example.com",
      current: "old password here",
      next: LONG,
    });
    expect(await screen.findByText("You are signed out everywhere")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Sign in" }).getAttribute("href")).toBe(
      "/sign-in?next=account",
    );
    expect(screen.queryByText(/belongs to another account/)).toBeNull();
    expect(document.body.innerHTML).not.toContain(LONG);
  });

  test("a wrong password is said at its field, and nothing else is lost", async () => {
    setPassword.mockRejectedValue(refused(401, "sign_in_failed"));
    await open();
    type("Password now", "wrong");
    type("New password", LONG);
    await press(button("Save the new password"));
    expect(await screen.findByText(/^This is not your password now/)).toBeTruthy();
    expect(document.activeElement).toBe(field("Password now"));
    expect(field("New password").value).toBe(LONG);
  });

  test("how strong it must be is for the server to say", async () => {
    setPassword.mockRejectedValue(refused(422, "weak_password"));
    await open();
    type("Password now", "x");
    type("New password", "short");
    await press(button("Save the new password"));
    expect(await screen.findByText(/^This password is too easy to guess/)).toBeTruthy();
  });

  test("a forgotten one is replaced after proving the phone, and is never sent as empty text", async () => {
    setPassword.mockRejectedValue(refused(403, "proof_needed"));
    await open();
    await press(button("I do not know my password"));
    expect(screen.queryByLabelText("Password now")).toBeNull();
    type("New password", LONG);
    await press(button("Save the new password"));
    expect(setPassword.mock.calls[0]?.[0]).toMatchObject({ current: null });
    const way = await screen.findByRole("link", { name: "Sign in again" });
    expect(way.getAttribute("href")).toBe("/sign-in?next=password");
  });

  test("a first password comes with an email, and the answer admits what it cannot say", async () => {
    read.mockResolvedValue(account({ hasPassword: false, email: null }));
    await open();
    expect(screen.queryByLabelText("Password now")).toBeNull();
    type("Email you sign in with", "grace@example.com");
    type("New password", LONG);
    await press(button("Save the new password"));
    expect(await screen.findByText(/belongs to another account/)).toBeTruthy();
  });

  test("after a lost answer the person hears which password to try", async () => {
    setPassword.mockRejectedValueOnce(lost());
    await open();
    type("Password now", "old");
    type("New password", LONG);
    await press(button("Save the new password"));
    expect(await screen.findByText(/try the new password first/)).toBeTruthy();
    expect(field("New password").disabled).toBe(true);
  });
});

test("being signed out already is what signing out everywhere asked for", async () => {
  const ending = vi.fn().mockRejectedValue(refused(401, "unauthenticated"));
  const adapter = accountAdapter({ signOutEverywhere: ending } as unknown as ApiClient);
  await expect(adapter.signOutEverywhere(null, "key")).resolves.toBeNull();
  ending.mockRejectedValue(refused(503, "unavailable"));
  await expect(adapter.signOutEverywhere(null, "key")).rejects.toThrow();
});
