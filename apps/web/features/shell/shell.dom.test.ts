// @vitest-environment happy-dom
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { createElement, type ReactNode } from "react";
import { afterEach, beforeEach, expect, test, vi } from "vitest";

import type { SyncState } from "../../components/syncNotices";
import { ClockProvider } from "../../lib/clock/ClockProvider";
import { LanguageProvider } from "../../lib/i18n/LanguageProvider";
import { ThemeProvider } from "../../theme/ThemeProvider";
import { breakpoint } from "../../theme/tokens";
import { demoClock, sampleSession, sampleSync } from "../demo/sampleData";
import { AppShell } from "./AppShell";

vi.mock("next/navigation", () => ({ useServerInsertedHTML: () => undefined }));

const happy = window as unknown as {
  happyDOM: { setViewport: (size: { width: number }) => void };
};
const switchOrganisation = vi.fn();
const signOut = vi.fn();

function open(page: ReactNode = "page", sync: SyncState = sampleSync.offline) {
  const shell = createElement(AppShell, {
    session: sampleSession("seller", null),
    sync,
    currentPage: "parcels",
    onOpenRefused: vi.fn(),
    switchOrganisation,
    signOut,
    children: page,
  });
  const withTheme = createElement(ThemeProvider, { nonce: undefined, children: shell });
  const withClock = createElement(ClockProvider, { clock: demoClock, children: withTheme });
  return render(createElement(LanguageProvider, { initial: "en", children: withClock }));
}

const button = (name: RegExp) => screen.getByRole("button", { name });
const press = (element: HTMLElement) => {
  element.focus();
  fireEvent.click(element);
};
const focusIsOn = (find: () => HTMLElement) =>
  waitFor(() => expect(document.activeElement).toBe(find()), { timeout: 15_000 });

beforeEach(() => {
  vi.clearAllMocks();
  happy.happyDOM.setViewport({ width: breakpoint.wide });
});
afterEach(cleanup);

test("signing out with unsent work asks first, starts on the safe choice and gives focus back", async () => {
  open();
  const opener = button(/^Sign out$/);
  press(opener);
  await focusIsOn(() => button(/Stay signed in/));
  expect(signOut).not.toHaveBeenCalled();
  press(button(/Stay signed in/));
  await focusIsOn(() => opener);
  expect(signOut).not.toHaveBeenCalled();
});

test("signing out deletes unsent work only after the confirming button", async () => {
  open();
  press(button(/^Sign out$/));
  await focusIsOn(() => button(/Stay signed in/));
  press(button(/Sign out and delete/));
  expect(signOut).toHaveBeenCalledTimes(1);
});

test("signing out with nothing unsent does not ask", () => {
  open("page", sampleSync.settled);
  press(button(/^Sign out$/));
  expect(signOut).toHaveBeenCalledTimes(1);
});

test("on a phone the more menu hands over to the organisation list and focus returns to More", async () => {
  happy.happyDOM.setViewport({ width: breakpoint.wide - 1 });
  open();
  const more = button(/^More$/);
  press(more);
  await focusIsOn(() => button(/^Close$/));
  press(button(/Change organisation/));
  await screen.findByText("Which organisation?");
  await focusIsOn(() => button(/^Close$/));
  press(button(/^Close$/));
  await focusIsOn(() => more);
  expect(switchOrganisation).not.toHaveBeenCalled();
});

test("without a network a link leaves the page and what was typed where they are, and says why", async () => {
  const onLine = vi.spyOn(navigator, "onLine", "get").mockReturnValue(false);
  const followed = vi.fn((event: Event) => event.preventDefault());
  const page = createElement(
    "div",
    { onClick: followed },
    createElement("a", { href: "/parcels" }, "Another page"),
    createElement("a", { href: "tel:+254700000000" }, "Call"),
    createElement("input", { "aria-label": "Typed", defaultValue: "half a name" }),
  );
  open(page);
  press(screen.getByText("Another page"));
  expect(followed).not.toHaveBeenCalled();
  const news = screen.getByText("That page needs a network").closest<HTMLElement>("[tabindex]");
  await focusIsOn(() => news ?? document.body);
  expect(news).toBeTruthy();
  expect(screen.getByLabelText<HTMLInputElement>("Typed").value).toBe("half a name");
  press(screen.getByText("Call"));
  expect(followed).toHaveBeenCalledTimes(1);
  onLine.mockReturnValue(true);
  press(screen.getByText("Another page"));
  expect(followed).toHaveBeenCalledTimes(2);
  onLine.mockRestore();
});

test("a page that breaks shows the error state, keeps the shell and can be tried again", () => {
  const silenced = vi.spyOn(console, "error").mockImplementation(() => undefined);
  let broken = true;
  const Page = () => {
    if (broken) throw new Error("broken page");
    return createElement("p", null, "works again");
  };
  open(createElement(Page));
  expect(button(/^Sign out$/)).toBeTruthy();
  broken = false;
  press(button(/Try again/));
  expect(screen.getByText("works again")).toBeTruthy();
  silenced.mockRestore();
});
