// @vitest-environment happy-dom
import { cleanup, screen } from "@testing-library/react";
import { createElement, createRef } from "react";
import { afterEach, expect, test, vi } from "vitest";

import { setScreen, showPage } from "../lib/testing/page";
import { ResponsiveDialog } from "./ResponsiveDialog";

vi.mock("next/navigation", () => ({ useServerInsertedHTML: () => undefined }));
afterEach(cleanup);

test.each(["phone", "wide"] as const)("on a %s screen the dialog is named by its title", (size) => {
  setScreen(size);
  showPage(
    createElement(ResponsiveDialog, {
      open: true,
      title: "Cancel this parcel?",
      safeAction: createRef<HTMLElement>(),
      onClose: () => undefined,
      onClosed: () => undefined,
      children: "It is not collected.",
    }),
  );
  const dialog = screen.getByRole("dialog", { name: "Cancel this parcel?" });
  expect(dialog.getAttribute("aria-modal")).toBe("true");
  expect(document.getElementById(dialog.getAttribute("aria-labelledby") ?? "")?.tagName).toBe("H2");
});

test.each(["phone", "wide"] as const)(
  "on a %s screen a dialog adds no style element, which the content policy would refuse",
  async (size) => {
    setScreen(size);
    const added: string[] = [];
    const watch = new MutationObserver((changes) => {
      for (const { addedNodes } of changes) {
        for (const node of addedNodes) {
          if (node instanceof HTMLStyleElement && !node.dataset.cssHash) added.push(node.outerHTML);
        }
      }
    });
    watch.observe(document, { childList: true, subtree: true });
    const dialog = (open: boolean) =>
      createElement(ResponsiveDialog, {
        open,
        title: "Cancel this parcel?",
        safeAction: createRef<HTMLElement>(),
        onClose: () => undefined,
        onClosed: () => undefined,
        children: "It is not collected.",
      });
    showPage(dialog(true));
    await screen.findByRole("dialog");
    watch.disconnect();
    expect(added.filter((one) => /rc-(?:util-locker|scrollbar-measure)/.test(one))).toEqual([]);
  },
);
