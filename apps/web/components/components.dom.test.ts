// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { createElement, type ReactElement } from "react";
import { afterEach, expect, test, vi } from "vitest";

import { TimeZoneProvider } from "../lib/format/TimeZoneProvider";
import { LanguageProvider } from "../lib/i18n/LanguageProvider";
import { ConflictField } from "./ConflictField";
import { Reference } from "./Reference";

const show = (children: ReactElement) =>
  render(
    createElement(LanguageProvider, {
      initial: "en",
      children: createElement(TimeZoneProvider, { timeZone: "Africa/Nairobi", children }),
    }),
  );

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

function stubClipboard(writeText: (text: string) => Promise<void>) {
  vi.stubGlobal("navigator", { ...window.navigator, clipboard: { writeText } });
}

test("the reference is copied as it is read out, and says so", async () => {
  const writeText = vi.fn(async () => undefined);
  stubClipboard(writeText);
  show(createElement(Reference, { code: "P3HX8RTC", at: 0 }));
  fireEvent.click(screen.getByRole("button"));
  await screen.findByText("Copied");
  expect(writeText).toHaveBeenCalledWith("P3HX 8RTC");
});

test("a refused clipboard is reported, not hidden", async () => {
  stubClipboard(() => Promise.reject(new Error("refused")));
  show(createElement(Reference, { code: "P3HX8RTC", at: 0 }));
  fireEvent.click(screen.getByRole("button"));
  await vi.waitFor(() => expect(screen.getByRole("status").textContent).not.toBe(""));
  expect(screen.queryByText("Copied")).toBeNull();
});

test("a conflict shows both values with their source and reports the choice", () => {
  const onChange = vi.fn();
  show(
    createElement(ConflictField, {
      label: "Phone",
      mine: "0712 000 111",
      theirs: "0712 000 222",
      theirName: "Samuel",
      theirTime: "14:09",
      value: "mine",
      onChange,
    }),
  );
  const mine = screen.getByRole<HTMLInputElement>("radio", { name: /0712 000 111/ });
  const theirs = screen.getByRole<HTMLInputElement>("radio", { name: /0712 000 222.*Samuel/ });
  expect(mine.checked).toBe(true);
  fireEvent.click(theirs);
  expect(onChange).toHaveBeenCalledWith("theirs");
});
