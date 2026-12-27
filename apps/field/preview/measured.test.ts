import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";

import type { Page } from "playwright-core";
import { afterAll, beforeAll, describe, expect, test } from "vitest";

import { cannotMeasure, openPreview, type Preview } from "./chrome";

const PADS = [
  "s1-code",
  "s1-code-wrong",
  "s4-type",
  "s4-type-wrong",
  "a4-code",
  "a5-digits",
  "a5-code",
  "a5-last-try",
];
const LANGUAGES = ["en", "sw"];
const HEIGHTS = [640, 740];
const LETTERS = [1, 1.3, 1.6, 2];
const KEYS = 12;
const TOUCH = 48;

interface Box {
  readonly label: string;
  readonly top: number;
  readonly bottom: number;
  readonly high: number;
  readonly wide: number;
  readonly isCovered: boolean;
}

/** Where a person's finger would land, and whether anything lies over it. */
function boxesOf(page: Page): Promise<readonly Box[]> {
  return page.evaluate(() => {
    const isKey = (label: string) =>
      /^(\d|Clear|Futa|Delete the last digit|Futa tarakimu ya mwisho)$/.test(label);
    const isTyped = (label: string) => /^(\d+ of \d+ typed|Tarakimu \d+ kati ya \d+)/.test(label);
    return [...document.querySelectorAll("[aria-label]")].flatMap((item) => {
      const label = item.getAttribute("aria-label") ?? "";
      if (!isKey(label) && !isTyped(label)) return [];
      const { top, bottom, left, right, height, width } = item.getBoundingClientRect();
      const there = document.elementFromPoint((left + right) / 2, (top + bottom) / 2);
      const isCovered = there === null || !(item.contains(there) || there.contains(item));
      return [{ label, top, bottom, high: height, wide: width, isCovered }];
    });
  });
}

/** What a page must not do on the smallest phone: hang over the side, or hide or shrink a button. */
function problemsOf(page: Page): Promise<readonly string[]> {
  return page.evaluate((touch) => {
    const found: string[] = [];
    const words = (item: Element) =>
      (item.getAttribute("aria-label") ?? item.textContent ?? "").slice(0, 40);
    const isScrolled = (item: Element) => {
      for (let up = item.parentElement; up !== null; up = up.parentElement) {
        if (/auto|scroll/.test(getComputedStyle(up).overflowY)) return true;
      }
      return false;
    };
    for (const item of document.querySelectorAll("#root *")) {
      const { left, right, width } = item.getBoundingClientRect();
      if (width > 0 && item.children.length === 0 && (left < -1 || right > innerWidth + 1)) {
        found.push(`over the side: ${words(item)}`);
      }
    }
    for (const item of document.querySelectorAll(
      "[role=button],[role=tab],[role=radio],[role=checkbox]",
    )) {
      const { top, bottom, height, width } = item.getBoundingClientRect();
      if (height < touch || width < touch) found.push(`too small: ${words(item)}`);
      if (!isScrolled(item) && (top < 0 || bottom > innerHeight)) {
        found.push(`out of reach: ${words(item)}`);
      }
    }
    for (const picture of document.querySelectorAll("[role=img]")) {
      const { top, bottom, left, right } = picture.getBoundingClientRect();
      const isWhole = top >= 0 && left >= 0 && bottom <= innerHeight && right <= innerWidth;
      if (!isScrolled(picture) && !isWhole) found.push(`not whole: ${words(picture)}`);
    }
    for (const tab of document.querySelectorAll("[role=tab]")) {
      const name = document.createRange();
      name.selectNodeContents(tab);
      const spans = [...name.getClientRects()].filter(({ width }) => width > 0);
      const box = tab.getBoundingClientRect();
      if (spans.some(({ left, right }) => left < box.left - 0.5 || right > box.right + 0.5)) {
        found.push(`runs into the next one: ${words(tab)}`);
      }
    }
    const texts = document.createTreeWalker(
      document.querySelector("#root") ?? document.body,
      NodeFilter.SHOW_TEXT,
    );
    for (let text = texts.nextNode(); text !== null; text = texts.nextNode()) {
      for (const { 0: word, index } of (text.nodeValue ?? "").matchAll(/\p{L}{4,}/gu)) {
        const span = document.createRange();
        span.setStart(text, index);
        span.setEnd(text, index + word.length);
        const lines = new Set([...span.getClientRects()].map(({ top }) => Math.round(top)));
        if (lines.size > 1) found.push(`cut in two: ${word}`);
      }
    }
    const areas = [...document.querySelectorAll("#root *")].filter((item) =>
      /auto|scroll/.test(getComputedStyle(item).overflowY),
    );
    const room = Math.max(...areas.map((item) => item.clientHeight));
    if (areas.length > 0 && room < 100) found.push(`only ${room} left to read in`);
    return found;
  }, TOUCH);
}

const LOOKS = 10;

/** A page measures its own buttons and can change once more after that. */
async function settled(page: Page): Promise<readonly string[]> {
  let problems = await problemsOf(page);
  for (let look = 1; look < LOOKS && problems.length > 0; look += 1) {
    await page.waitForTimeout(50);
    problems = await problemsOf(page);
  }
  return problems;
}

describe.skipIf(cannotMeasure)("measured in a browser", () => {
  let preview: Preview;
  let page: Page;
  let folder: string;
  beforeAll(async () => {
    folder = await mkdtemp(join(tmpdir(), "field-preview-"));
    preview = await openPreview(folder);
    page = await preview.browser.newPage();
    await page.goto(`${preview.address}#state=s1-code`);
    await page.evaluate(() => document.fonts.ready.then(() => undefined));
  }, 120_000);
  afterAll(async () => {
    await preview?.close();
    await rm(folder, { recursive: true, force: true });
  });

  const show = (state: string, language: string, letters: number) =>
    page.evaluate(async (address) => {
      location.hash = address;
      const turn = () => new Promise((resolve) => setTimeout(resolve, 0));
      for (let n = 0; n < 4; n += 1) await turn();
      await new Promise((resolve) => requestAnimationFrame(resolve));
    }, `state=${state}&lang=${language}&text=${letters}`);

  test.each(HEIGHTS)(
    "every key and what was typed are in view together, %i high, at every size of letters",
    async (height) => {
      await page.setViewportSize({ width: 360, height });
      for (const state of PADS) {
        for (const language of LANGUAGES) {
          for (const letters of LETTERS) {
            const where = `${state} ${language} ${letters}`;
            await show(state, language, letters);
            const boxes = await boxesOf(page);
            expect([where, boxes.length]).toEqual([where, KEYS + 1]);
            const outside = boxes.filter(
              ({ top, bottom, isCovered }) => top < 0 || bottom > height || isCovered,
            );
            expect([where, outside]).toEqual([where, []]);
            const lowest = Math.min(...boxes.slice(1).map(({ high }) => high));
            expect([where, lowest >= TOUCH]).toEqual([where, true]);
          }
        }
      }
    },
    60_000,
  );

  test("no page is wider than the phone, and what is pressed is large enough and in reach", async () => {
    await page.setViewportSize({ width: 360, height: 640 });
    const names = await page.evaluate(() => (globalThis as { stateNames?: string[] }).stateNames);
    const problems: string[] = [];
    for (const state of names ?? []) {
      for (const language of LANGUAGES) {
        for (const letters of [1, 2]) {
          await show(state, language, letters);
          for (const problem of await settled(page)) {
            problems.push(`${state} ${language} ${letters}: ${problem}`);
          }
        }
      }
    }
    expect(names?.length).toBeGreaterThan(200);
    expect(problems).toEqual([]);
  }, 300_000);
});
