import { expect, test } from "vitest";

import { color as web } from "../../../web/theme/tokens";
import { contrast } from "./contrast";
import { color, size, text, tone } from "./tokens";

const OWN = new Set(["link", "camera", "textDisabled"]);

test("the brand colours are the web's", () => {
  const shared = Object.entries(color).filter(([name]) => !OWN.has(name));
  expect(shared.length).toBeGreaterThan(10);
  for (const [name, value] of shared)
    expect([name, value]).toEqual([name, web[name as keyof typeof web]]);
});

const pairs: [string, string, string][] = [
  ...Object.entries(tone).map(([name, { text: ink, fill }]): [string, string, string] => [
    name,
    ink,
    fill,
  ]),
  ["text on the page", color.text, color.page],
  ["secondary on the page", color.textSecondary, color.page],
  ["secondary on a card", color.textSecondary, color.surface],
  ["link on the page", color.link, color.page],
  ["words on a closed button", color.textDisabled, color.surfaceSunk],
  ["words on the bar", color.onDark, color.ink],
  ["words on yellow", color.ink, color.brand],
  ["words to say", color.ink, color.brandSoft],
];

test.each(pairs)("%s is readable in the sun", (_, ink, fill) => {
  expect(contrast(ink, fill)).toBeGreaterThanOrEqual(7);
});

test("targets and words are large enough", () => {
  expect(Math.min(size.touch, size.button, size.buttonLarge, size.key)).toBeGreaterThanOrEqual(48);
  expect(Math.min(...Object.values(text).map((kind) => kind.size))).toBeGreaterThanOrEqual(16);
});
