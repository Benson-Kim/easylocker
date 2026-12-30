// @vitest-environment happy-dom
import { cleanup, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, describe, expect, test, vi } from "vitest";

import { button, press, showPage } from "../lib/testing/page";
import { DialogActions, type DialogActionsProps } from "./DialogActions";

vi.mock("next/navigation", () => ({ useServerInsertedHTML: () => undefined }));
afterEach(cleanup);

const onConfirm = vi.fn();
const onClose = vi.fn();
const show = (more: Partial<DialogActionsProps> = {}) =>
  showPage(
    createElement(DialogActions, {
      confirm: "Remove",
      keep: "Keep in the team",
      isBusy: false,
      isUnknown: false,
      onConfirm,
      onClose,
      ...more,
    }),
  );
const names = () => screen.getAllByRole("button").map((one) => one.textContent);
const main = () => document.querySelector(".ant-btn-primary")?.textContent;

describe("the two buttons of a question", () => {
  test("lead with the way out when something would be taken away", () => {
    show({ isDanger: true });
    expect([names(), main()]).toEqual([["Keep in the team", "Remove"], "Keep in the team"]);
  });

  test("lead with what was asked when nothing would", () => {
    show({ confirm: "Save", keep: "Close" });
    expect([names(), main()]).toEqual([["Save", "Close"], "Save"]);
  });

  test.each([true, false])(
    "lead with checking when no answer came (danger: %s)",
    async (isDanger) => {
      show({ isDanger, isUnknown: true });
      expect([names(), main()]).toEqual([["Check again", "Close"], "Check again"]);
      expect(document.activeElement?.textContent).toBe("Check again");
      await press(button("Check again"));
      expect(onConfirm).toHaveBeenCalledOnce();
    },
  );

  test("leave no way out while the answer is on its way", () => {
    show({ isDanger: true, isBusy: true });
    expect(button("Keep in the team")).toHaveProperty("disabled", true);
  });
});
