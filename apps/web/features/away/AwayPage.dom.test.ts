// @vitest-environment happy-dom
import { cleanup, render, waitFor } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, expect, test, vi } from "vitest";

import { AwayPage } from "./AwayPage";

const unregister = vi.fn(async () => true);
const register = vi.fn(async () => undefined);
Object.defineProperty(navigator, "serviceWorker", {
  configurable: true,
  value: { register, getRegistrations: async () => [{ unregister }] },
});
afterEach(() => {
  cleanup();
  vi.clearAllMocks();
});

test("puts the worker on the device, and asks for it past every cache", async () => {
  render(createElement(AwayPage, { isWanted: true }));
  await waitFor(() => expect(register).toHaveBeenCalledOnce());
  expect(register).toHaveBeenCalledWith("/worker.js", { updateViaCache: "none" });
  expect(unregister).not.toHaveBeenCalled();
});

test("takes it off, and never puts it back, once it is switched off", async () => {
  render(createElement(AwayPage, { isWanted: false }));
  await waitFor(() => expect(unregister).toHaveBeenCalledOnce());
  expect(register).not.toHaveBeenCalled();
});
