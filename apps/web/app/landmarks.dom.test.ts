// @vitest-environment happy-dom
import { cleanup } from "@testing-library/react";
import { type ComponentType, createElement } from "react";
import { afterEach, expect, test, vi } from "vitest";

import { sampleSession, sampleSync } from "../features/demo/sampleData";
import { AppShell } from "../features/shell/AppShell";
import { setScreen, showPage } from "../lib/testing/page";
import PortalError from "./(portal)/error";
import PortalNotFound from "./(portal)/not-found";
import RootError from "./error";
import RootNotFound from "./not-found";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn() }),
}));
afterEach(cleanup);

const failure = { error: new Error("bug"), retry: () => undefined };
const mains = () => document.querySelectorAll("main").length;

test.each([
  ["an address that is not there", PortalNotFound as ComponentType<object>],
  ["a page that broke", PortalError as unknown as ComponentType<object>],
])("%s has one main landmark inside the portal", (_, Page) => {
  setScreen("phone");
  showPage(
    createElement(AppShell, {
      session: sampleSession("seller", "njeri"),
      sync: sampleSync.settled,
      currentPage: null,
      onOpenRefused: () => undefined,
      switchOrganisation: () => undefined,
      signOut: () => undefined,
      children: createElement(Page, failure),
    }),
  );
  expect(document.querySelector("main h1, main h2")).toBeTruthy();
  expect(mains()).toBe(1);
});

test.each([
  ["an address that is not there", RootNotFound as ComponentType<object>],
  ["a page that broke", RootError as unknown as ComponentType<object>],
])("%s has one outside it", (_, Page) => {
  showPage(createElement(Page, failure));
  expect(mains()).toBe(1);
});
