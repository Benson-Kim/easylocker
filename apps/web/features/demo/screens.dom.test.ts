// @vitest-environment happy-dom
import { act, cleanup, screen } from "@testing-library/react";
import { createElement } from "react";
import { afterEach, beforeAll, describe, expect, test, vi } from "vitest";

import { switches } from "../../lib/switches";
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
  test.each(everything)("%s, %s", async (id, state) => {
    const page = createElement(DemoPreview, { query: { screen: id, state } });
    await act(async () => {
      showPage(page, language);
      await Promise.resolve();
    });
    const main = document.querySelector("main");
    expect(main?.textContent.trim()).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/\{\w+\}|undefined|NaN/);
    expect(document.body.textContent).not.toMatch(/\+254/);
    const values = [...document.querySelectorAll("input")].map(({ value }) => value).join(" ");
    expect(values).not.toMatch(/\+254/);
    const unlabelled = [...document.body.querySelectorAll(FIELDS)].filter(
      (one) => !isLabelled(one),
    );
    expect(unlabelled.map((one) => one.outerHTML)).toEqual([]);
  });
});

test("the demo keeps what the live pages leave out until the server can do it", async () => {
  expect(switches).toEqual({ payOnDelivery: false, refundPromise: false });
  setScreen("wide");
  const show = async (query: Record<string, string>) => {
    cleanup();
    await act(async () => {
      showPage(createElement(DemoPreview, { query }));
      await Promise.resolve();
    });
  };
  await show({ screen: "A4", state: "ready" });
  expect(screen.getByLabelText("Amount the recipient pays you, if any")).toBeTruthy();
  expect(screen.queryByText("Pay on delivery is not available yet.")).toBeNull();
  await show({ screen: "A3", state: "cancelAsk" });
  expect(await screen.findByText(/^You get the full KES.\d+ back/)).toBeTruthy();
});
