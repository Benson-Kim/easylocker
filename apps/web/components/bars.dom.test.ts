// @vitest-environment happy-dom
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { cleanup } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, expect, test, vi } from "vitest";

import { showPage } from "../lib/testing/page";
import { cssVariables } from "../theme/cssVariables";
import { ActionBar } from "./ActionBar";
import { BottomNav } from "./BottomNav";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

const read = (path: string) => readFileSync(fileURLToPath(new URL(path, import.meta.url)), "utf8");
const height = (name: string) => document.documentElement.style.getPropertyValue(name);

test("each bar says how tall it really is, and stops when it is gone", () => {
  vi.spyOn(HTMLElement.prototype, "offsetHeight", "get").mockImplementation(function (
    this: HTMLElement,
  ) {
    return this.tagName === "NAV" ? 81 : 97;
  });
  const nav = createElement(BottomNav, {
    tabs: ["home", "parcels", "book"],
    current: "home",
    moreOpen: false,
    onOpenMore: () => undefined,
  });
  const view = showPage(createElement("div", null, nav, createElement(ActionBar, null, "Next")));
  expect([height("--el-bar-nav"), height("--el-bar-action")]).toEqual(["81px", "97px"]);
  view.unmount();
  expect([height("--el-bar-nav"), height("--el-bar-action")]).toEqual(["", ""]);
});

test("the page keeps what has focus above both bars, and lets go of them on a low screen", () => {
  expect(read("../app/globals.css")).toMatch(
    /scroll-padding-bottom:\s*calc\(\s*var\(--el-shell-bars\) \* \(var\(--el-bar-nav\) \+ var\(--el-bar-action\)\)/,
  );
  for (const sheet of ["./BottomNav.module.css", "./ActionBar.module.css"]) {
    expect(read(sheet)).toContain("position: var(--el-shell-bar-position)");
  }
  expect(cssVariables).toMatch(
    /@media \(max-height: 480px\)\{:root\{--el-shell-bar-position:static;--el-shell-bars:0\}\}/,
  );
});
