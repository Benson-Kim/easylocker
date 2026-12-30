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
