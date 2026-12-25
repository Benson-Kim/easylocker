// @vitest-environment happy-dom
import { act, cleanup } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeAll, describe, expect, test, vi } from "vitest";

import { setScreen, showPage } from "../../lib/testing/page";
import { DemoPreview } from "./DemoPreview";
import { DEMO_SCREEN_IDS, screenStates } from "./screens";

vi.mock("next/navigation", () => ({
  useServerInsertedHTML: () => undefined,
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
}));

const everything = DEMO_SCREEN_IDS.flatMap((id) =>
  screenStates(id).map(([state]) => [id, state] as const),
);
const FIELDS = "input:not([type=hidden]), textarea, select";

function isLabelled(field: Element): boolean {
  const { id } = field;
  return (
    field.hasAttribute("aria-label") ||
    field.hasAttribute("aria-labelledby") ||
    field.closest("label") !== null ||
    field.closest("[aria-hidden=true]") !== null ||
    (id !== "" && document.querySelector(`label[for="${CSS.escape(id)}"]`) !== null)
  );
}

beforeAll(() => setScreen("phone"));
afterEach(cleanup);

describe.each(["en", "sw"] as const)("every demo screen in %s", (language) => {
  test.each(everything)("%s, %s", async (screen, state) => {
    const page = createElement(DemoPreview, { query: { screen, state } });
    await act(async () => {
      showPage(page, language);
      await Promise.resolve();
    });
    const main = document.querySelector("main");
    expect(main?.textContent.trim()).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/\{\w+\}|undefined|NaN/);
    const unlabelled = [...document.body.querySelectorAll(FIELDS)].filter(
      (one) => !isLabelled(one),
    );
    expect(unlabelled.map((one) => one.outerHTML)).toEqual([]);
  });
});
