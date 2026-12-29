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

const BUYERS = ["412", "413", "418", "433", "447", "499"];
/** Where a buyer's number stands because somebody has just typed it, compares it or asked for it. */
const ASKED_FOR = new Set(["staffParcel numberShown"]);
/** Our own people, whose last digits tell two of one name apart. */
const COLLEAGUES =
  /^(people|person|askRole|notices|correctHolder|giveToRider) |^approval (forYouPerson|forYouMove|roleAboutYou|roleEmergency)$/;
const TYPED_ON = new Set(["A4"]);

/** The digits of a buyer that a picture of the page would give away. What is in a field is typed. */
function digitsShown(text: string): string[] {
  const ends = BUYERS.filter((end) => new RegExp(`(?<![\\d,.])${end}(?![\\d,.])`).test(text));
  return [...ends, ...(text.match(/(ends in|inaishia na)\s*\d+/gi) ?? [])];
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
    if (
      !TYPED_ON.has(id) &&
      !COLLEAGUES.test(`${id} ${state}`) &&
      !ASKED_FOR.has(`${id} ${state}`)
    ) {
      expect(digitsShown(document.body.textContent)).toEqual([]);
    }
    const unlabelled = [...document.body.querySelectorAll(FIELDS)].filter(
      (one) => !isLabelled(one),
    );
    expect(unlabelled.map((one) => one.outerHTML)).toEqual([]);
  });
});

test("the demo keeps what the live pages leave out until the server can do it", async () => {
  expect(switches).toEqual({ refundPromise: false });
  setScreen("wide");
  const show = async (query: Record<string, string>) => {
    cleanup();
    await act(async () => {
      showPage(createElement(DemoPreview, { query }));
      await Promise.resolve();
    });
  };
  await show({ screen: "A3", state: "cancelAsk" });
  expect(await screen.findByText(/^You get the full KES.\d+ back/)).toBeTruthy();
});
