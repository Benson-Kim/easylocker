// @vitest-environment happy-dom
import { act, cleanup, renderHook } from "@testing-library/react";
import { createElement, type ReactNode } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import { ClockProvider } from "../../lib/clock/ClockProvider";
import { quoteRequestOf } from "./model";
import { doorForm, quoteOf } from "./testing";
import { useQuote } from "./useQuote";

const MINUTE = 60_000;
const DAY = 24 * 60 * MINUTE;

beforeEach(() => void vi.useFakeTimers());
afterEach(() => {
  cleanup();
  vi.useRealTimers();
});

test.each([
  ["three days ahead", 3 * DAY],
  ["a year behind", -365 * DAY],
])("a phone whose clock is %s asks for a price again only when it ends", async (_, ahead) => {
  const ask = vi.fn(async () => quoteOf());
  const request = quoteRequestOf(doorForm);
  const wrapper = ({ children }: { children: ReactNode }) =>
    createElement(ClockProvider, { clock: () => Date.now() + ahead, children });
  renderHook(() => useQuote({ ask, request, online: true }), { wrapper });
  // In small steps, because the page is drawn again only between them.
  const pass = async (ms: number) => {
    for (let passed = 0; passed < ms; passed += 6_000) {
      await act(async () => void (await vi.advanceTimersByTimeAsync(6_000)));
    }
  };
  await pass(MINUTE);
  expect(ask).toHaveBeenCalledTimes(1);
  await pass(14.5 * MINUTE);
  expect(ask).toHaveBeenCalledTimes(2);
});
