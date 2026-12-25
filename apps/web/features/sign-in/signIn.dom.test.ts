// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { createElement } from "react";
import { renderToString } from "react-dom/server";
import { afterEach, beforeEach, describe, expect, test, vi } from "vitest";

import {
  button,
  field,
  lost,
  pageElement,
  press,
  refused,
  showPage,
  type,
} from "../../lib/testing/page";
import { createApiClient } from "../../lib/api/client";
import { signInAdapter } from "./adapter";
import type { SignInPort } from "./port";
import { SignIn } from "./SignIn";

vi.mock("next/navigation", () => ({ useServerInsertedHTML: () => undefined }));

const port = {
  withPassword: vi.fn<SignInPort["withPassword"]>(),
  requestCode: vi.fn<SignInPort["requestCode"]>(),
  withCode: vi.fn<SignInPort["withCode"]>(),
};
const onSignedIn = vi.fn();
const open = (online = true) => showPage(createElement(SignIn, { port, onSignedIn, online }));
const submit = () => press(button(/^(Sign in|Send a code)$/));

beforeEach(() => {
  vi.resetAllMocks();
  port.withPassword.mockResolvedValue("signedIn");
  port.withCode.mockResolvedValue("signedIn");
  port.requestCode.mockResolvedValue({ validForSeconds: 300 });
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

async function tryPassword(email = "a@example.com") {
  type("Email", email);
  type("Password", "a wrong secret");
  await submit();
}

async function reachCode() {
  await press(screen.getByRole("radio", { name: "Phone and code" }));
  type("Phone number", "0712 000 111");
  await submit();
}

test("without a network nothing is sent, and the page says why", async () => {
  open(false);
  expect(screen.getByText("You are offline")).toBeTruthy();
  expect(button("Sign in")).toHaveProperty("disabled", true);
  expect(screen.getByText("You need a network to sign in.")).toBeTruthy();
});

test("the password can be read before it is sent", async () => {
  open();
  type("Password", "a wrong secret");
  expect(field("Password").type).toBe("password");
  await press(button("Show the password"));
  expect(field("Password").type).toBe("text");
});

describe("with a password", () => {
  test("signs in and forgets what was typed", async () => {
    open();
    await tryPassword(" a@example.com ");
    expect(port.withPassword).toHaveBeenCalledWith(
      { email: "a@example.com", password: "a wrong secret" },
      expect.any(String),
    );
    expect(onSignedIn).toHaveBeenCalledTimes(1);
    expect(field("Password").value).toBe("");
  });

  test("what was typed before the page was ready is kept and sent", async () => {
    const page = pageElement(createElement(SignIn, { port, onSignedIn, online: true }));
    const container = document.body.appendChild(document.createElement("div"));
    container.innerHTML = renderToString(page);
    for (const [name, value] of [
      ["email", "early@example.com"],
      ["password", "early secret"],
    ] as const) {
      const input = container.querySelector<HTMLInputElement>(`input[name=${name}]`);
      if (input) input.value = value;
    }
    render(page, { container, hydrate: true });
    await submit();
    expect(port.withPassword).toHaveBeenCalledWith(
      { email: "early@example.com", password: "early secret" },
      expect.any(String),
    );
    container.remove();
  });

  test("asks for what is missing before sending anything", async () => {
    open();
    await submit();
    expect(screen.getAllByRole("alert")).toHaveLength(2);
    expect(port.withPassword).not.toHaveBeenCalled();
  });

  test("a wrong secret and an unknown account read exactly the same", async () => {
    const said: string[] = [];
    for (const [email, reference] of [
      ["known@example.com", "E7K4MQ29"],
      ["nobody@example.com", "P3HX8RTC"],
    ] as const) {
      port.withPassword.mockRejectedValueOnce(refused(401, "sign_in_failed", { reference }));
      open();
      await tryPassword(email);
      said.push((await screen.findByRole("alert")).textContent);
      cleanup();
    }
    expect(said[0]).toBe(said[1]);
    expect(said[0]).toContain("email or password is not right");
  });

  test("each new try after an answer has its own key", async () => {
    port.withPassword.mockRejectedValue(refused(401, "sign_in_failed"));
    open();
    await tryPassword();
    await submit();
    const keys = port.withPassword.mock.calls.map(([, key]) => key);
    expect(new Set(keys).size).toBe(2);
  });

  test("a lockout says until when", async () => {
    const retryAt = Date.parse("2026-12-24T11:30:00Z");
    port.withPassword.mockRejectedValue(refused(429, "too_many_requests", { retryAt }));
    open();
    await tryPassword();
    expect(await screen.findByText(/Try again at 14:30/)).toBeTruthy();
  });

  test.each([
    [401, "sign_in_failed", /email or password is not right/],
    [403, "try_later", /could not sign you in/],
  ])("a %d that asks to wait says until when, rounded up", async (status, code, title) => {
    const retryAt = Date.parse("2026-12-24T11:29:10Z");
    port.withPassword.mockRejectedValue(refused(status, code, { retryAt }));
    open();
    await tryPassword();
    expect(await screen.findByText(title)).toBeTruthy();
    expect(screen.getByText(/Wait until 14:30/)).toBeTruthy();
  });

  test("no network is not called a wrong password", async () => {
    port.withPassword.mockRejectedValue(lost());
    open();
    await tryPassword();
    expect(await screen.findByText("We could not reach our system")).toBeTruthy();
    expect(field("Password").value).toBe("a wrong secret");
  });

  test("a fault gives a reference to quote", async () => {
    port.withPassword.mockRejectedValue(refused(500, "internal", { reference: "E7K4MQ29" }));
    open();
    await tryPassword();
    expect((await screen.findByRole("alert")).textContent).toMatch(/E7K4\sMQ29/);
  });

  test("the form posts, so a password never lands in the address bar", () => {
    open();
    expect(document.querySelector("form")?.method).toBe("post");
  });
});

describe("with a phone and a code", () => {
  test("never says whether the number is registered", async () => {
    open();
    await reachCode();
    expect(screen.getByText(/^If 0712 000 111 is registered/)).toBeTruthy();
    type("Code from the SMS", "123 456");
    await submit();
    expect(port.withCode).toHaveBeenCalledWith(
      { phone: "0712 000 111", code: "123456" },
      expect.any(String),
    );
    expect(onSignedIn).toHaveBeenCalledTimes(1);
  });

  test("a wrong code can be replaced by a new one", async () => {
    port.withCode.mockRejectedValue(refused(401, "sign_in_failed"));
    open();
    await reachCode();
    type("Code from the SMS", "000000");
    await submit();
    expect(await screen.findByText(/code is not right, or it has expired/)).toBeTruthy();
    await press(button("Send a new code"));
    expect(port.requestCode).toHaveBeenCalledTimes(2);
    expect(screen.queryByText(/code is not right/)).toBeNull();
    expect(field("Code from the SMS").value).toBe("");
  });

  test("says when the code has run out", async () => {
    port.requestCode.mockResolvedValue({ validForSeconds: -60 });
    open();
    await reachCode();
    expect(await screen.findByText("The code has expired")).toBeTruthy();
  });

  test("a number the server cannot read is shown on the field", async () => {
    port.requestCode.mockRejectedValue(refused(422, "invalid_phone"));
    open();
    await reachCode();
    expect(field("Phone number").getAttribute("aria-invalid")).toBe("true");
  });

  test("a forgotten password leads to a code", async () => {
    open();
    await press(button("Use a code"));
    expect(field("Phone number")).toBeTruthy();
    fireEvent.submit(document.querySelector("form") as HTMLFormElement);
    expect(port.requestCode).not.toHaveBeenCalled();
  });
});

describe("platform staff", () => {
  test("a right password asks for a code, and both are sent together under a new key", async () => {
    port.withPassword.mockResolvedValueOnce("codeNeeded");
    open();
    await tryPassword();
    expect(await screen.findByText(/Your password is right/)).toBeTruthy();
    expect(onSignedIn).not.toHaveBeenCalled();
    type("Code from the SMS", "123 456");
    await submit();
    const [first, second] = port.withPassword.mock.calls;
    expect(second?.[0]).toEqual({
      email: "a@example.com",
      password: "a wrong secret",
      code: "123456",
    });
    expect(second?.[1]).not.toBe(first?.[1]);
    expect(onSignedIn).toHaveBeenCalledTimes(1);
  });

  test("a wrong code is called a wrong code, and a new one can be asked for", async () => {
    port.withPassword
      .mockResolvedValueOnce("codeNeeded")
      .mockRejectedValueOnce(refused(401, "sign_in_failed"))
      .mockResolvedValueOnce("codeNeeded");
    open();
    await tryPassword();
    type("Code from the SMS", "000000");
    await submit();
    expect(await screen.findByText(/code is not right, or it has expired/)).toBeTruthy();
    await press(button("Send a new code"));
    expect(port.withPassword.mock.calls[2]?.[0]).not.toHaveProperty("code");
    expect(field("Code from the SMS").value).toBe("");
    await press(button("Start again"));
    expect(field("Email").value).toBe("a@example.com");
  });

  test("a code alone leads to the password, and says why", async () => {
    port.withCode.mockResolvedValue("passwordNeeded");
    open();
    await reachCode();
    type("Code from the SMS", "123456");
    await submit();
    expect(await screen.findByText("Sign in with your email and password")).toBeTruthy();
    expect(field("Password")).toBeTruthy();
    expect(onSignedIn).not.toHaveBeenCalled();
  });

  test("the adapter turns only these two refusals into a next step", async () => {
    const answering = (code: string) => {
      const body = { error: { code, message: code, reference: "E7K4MQ29", fields: [] } };
      const fetch = async () => Response.json(body, { status: 401 });
      return signInAdapter(createApiClient({ fetch, clock: () => 0 }));
    };
    const secret = { email: "a@example.com", password: "x" };
    const code = { phone: "0712 000 111", code: "123456" };
    expect(await answering("code_needed").withPassword(secret, "k")).toBe("codeNeeded");
    expect(await answering("password_needed").withCode(code, "k")).toBe("passwordNeeded");
    await expect(answering("sign_in_failed").withPassword(secret, "k")).rejects.toThrow();
    await expect(answering("code_needed").withCode(code, "k")).rejects.toThrow();
  });
});
