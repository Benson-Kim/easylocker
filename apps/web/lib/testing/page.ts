import { act, configure, fireEvent, render, screen } from "@testing-library/react";
import { createElement, type ReactElement, StrictMode } from "react";

import { ThemeProvider } from "../../theme/ThemeProvider";
import { breakpoint } from "../../theme/tokens";
import { ApiFailure } from "../api/failure";
import { type Problem, type ProblemCode, unreachable } from "../api/problem";
import { type Clock, ClockProvider } from "../clock/ClockProvider";
import { TimeZoneProvider } from "../format/TimeZoneProvider";
import { LanguageProvider } from "../i18n/LanguageProvider";
import type { Language } from "../i18n/translate";

// The first page of a file waits for its modules, which takes seconds on a busy machine.
configure({ asyncUtilTimeout: 5_000 });

export const NOW = Date.parse("2026-12-24T11:12:00Z");

export function pageElement(
  page: ReactElement,
  language: Language = "en",
  clock: Clock = () => Date.now(),
): ReactElement {
  const zoned = createElement(TimeZoneProvider, { timeZone: "Africa/Nairobi", children: page });
  const themed = createElement(ThemeProvider, { nonce: undefined, children: zoned });
  const timed = createElement(ClockProvider, { clock, children: themed });
  const worded = createElement(LanguageProvider, { initial: language, children: timed });
  return createElement(StrictMode, null, worded);
}

/** Shows a page as the app does, in strict mode, so effects have to survive running twice. */
export const showPage = (page: ReactElement, language: Language = "en") =>
  render(pageElement(page, language));

export function refused(
  status: number,
  code: ProblemCode,
  more: Partial<Problem> = {},
): ApiFailure {
  const problem = { ...unreachable(), recognised: true, status, code, ...more };
  return new ApiFailure(problem, Date.now());
}

/** A code that this release has never heard of, as a newer server may send. */
export const unheardOf = (code: string) => code as ProblemCode;

export const lost = () => new ApiFailure(unreachable(), Date.now());

export const button = (name: RegExp | string) => screen.getByRole("button", { name });
export const field = (name: RegExp | string) => screen.getByLabelText<HTMLInputElement>(name);

export function type(name: RegExp | string, value: string): void {
  fireEvent.change(field(name), { target: { value } });
}

/** Clicks, and lets whatever it started settle. */
export async function press(element: HTMLElement): Promise<void> {
  await act(async () => {
    fireEvent.click(element);
    await Promise.resolve();
  });
}

const happy = globalThis as unknown as {
  happyDOM?: { setViewport: (size: { width: number }) => void };
};

export function setScreen(size: "phone" | "wide"): void {
  happy.happyDOM?.setViewport({ width: size === "wide" ? breakpoint.wide : 360 });
}
