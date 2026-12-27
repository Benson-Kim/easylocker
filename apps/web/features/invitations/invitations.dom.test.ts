// @vitest-environment happy-dom
import { cleanup, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import type { ApiClient } from "../../lib/api/client";
import { button, lost, press, refused, setScreen, showPage, type } from "../../lib/testing/page";
import { invitationsAdapter } from "./adapter";
import { Invitations } from "./Invitations";
import { passwordProblem } from "./model";
import type { InvitationsPort } from "./port";

const port = {
  answer: vi.fn<InvitationsPort["answer"]>(),
  setPassword: vi.fn<InvitationsPort["setPassword"]>(),
};
const did = { onAnswered: vi.fn(), onSignInAgain: vi.fn(), onPasswordSet: vi.fn() };
const PASSWORD = "lamp river goat nine";

function open(role = "maintenance") {
  const invitations = [{ id: "i", organisationName: "Mfano", role }];
  showPage(createElement(Invitations, { port, invitations, online: true, ...did }));
}

beforeEach(() => {
  setScreen("phone");
  vi.resetAllMocks();
});
afterEach(cleanup);

describe("an invited person", () => {
  test("is told what the work is, and can say no", async () => {
    open();
    expect(screen.getByText("You are invited to work here as: Maintenance")).toBeTruthy();
    port.answer.mockResolvedValue(null);
    await press(button("Say no"));
    expect(port.answer.mock.calls[0]?.[0]).toEqual({ invitationId: "i", accepts: false });
    expect(did.onAnswered).toHaveBeenCalledTimes(1);
  });

  test("who accepts a role with us signs in once more, anybody else goes straight in", async () => {
    port.answer.mockResolvedValue(null);
    open();
    await press(button("Accept"));
    expect(did.onAnswered).not.toHaveBeenCalled();
    await press(button("Sign in again"));
    expect(did.onSignInAgain).toHaveBeenCalledTimes(1);
    cleanup();
    open("seller_staff");
    await press(button("Accept"));
    expect(did.onAnswered).toHaveBeenCalledTimes(1);
  });

  test("without a password sets one first, and what the server refuses is said before", async () => {
    open();
    port.answer.mockRejectedValue(refused(409, "password_needed"));
    await press(button("Accept"));
    expect(screen.getByText("Set a password first")).toBeTruthy();
    await press(button("Save and sign out"));
    expect(screen.getByText("Write a whole email address.")).toBeTruthy();
    expect(screen.getByText("Use 12 to 128 characters.")).toBeTruthy();
    type("Email", "peter@example.test");
    type("New password", PASSWORD);
    type("New password again", "something else");
    await press(button("Save and sign out"));
    expect(screen.getByText("The two are not the same.")).toBeTruthy();
    expect(port.setPassword).not.toHaveBeenCalled();
    type("New password again", PASSWORD);
    port.setPassword.mockResolvedValue(null);
    await press(button("Save and sign out"));
    expect(port.setPassword.mock.calls[0]?.[0]).toEqual({
      ...{ email: "peter@example.test", password: PASSWORD },
    });
    expect(did.onPasswordSet).toHaveBeenCalledTimes(1);
  });

  test.each([
    [refused(409, "leave_other_organisations_first"), "You still belong to a business"],
    [refused(404, "not_found"), "This is no longer here"],
    [lost(), "We do not know if this was saved"],
  ])("hears why it did not work", async (failure, says) => {
    open();
    port.answer.mockRejectedValue(failure);
    await press(button("Accept"));
    expect(screen.getByText(says)).toBeTruthy();
    expect(did.onAnswered).not.toHaveBeenCalled();
  });
});

test.each([
  ["short", "a@b.co", "length"],
  ["aaaaaaaaaaaaaaab", "a@b.co", "same"],
  ["my peter password", "Peter@b.co", "email"],
  [PASSWORD, "peter@b.co", null],
])("%j as a password for %s", (password, email, problem) => {
  expect(passwordProblem(password, email)).toBe(problem);
});

test("each step goes to its own address, and the password only into the body", async () => {
  const write = vi.fn<ApiClient["write"]>().mockResolvedValue(null as never);
  const adapter = invitationsAdapter({ write } as unknown as ApiClient);
  await adapter.answer({ invitationId: "i", accepts: true }, "k");
  await adapter.answer({ invitationId: "i", accepts: false }, "k");
  await adapter.setPassword({ email: "a@b.co", password: PASSWORD }, "k");
  expect(write.mock.calls.map(([method, path]) => `${method} ${path}`)).toEqual([
    ...["POST /invitations/i/accept", "POST /invitations/i/decline"],
    "PUT /account/password-sign-in",
  ]);
});
