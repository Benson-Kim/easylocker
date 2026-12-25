import { readdirSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, test } from "vitest";

import { antTheme, antThemeWide } from "./antTheme";
import { cssVariables } from "./cssVariables";
import { color, tone } from "./tokens";

const root = fileURLToPath(new URL("..", import.meta.url));
const canvas = fileURLToPath(new URL("../../../docs/design/canvas/", import.meta.url));

function luminance(hex: string): number {
  const [red = 0, green = 0, blue = 0] = [1, 3, 5]
    .map((at) => Number.parseInt(hex.slice(at, at + 2), 16) / 255)
    .map((part) => (part <= 0.04045 ? part / 12.92 : ((part + 0.055) / 1.055) ** 2.4));
  return 0.2126 * red + 0.7152 * green + 0.0722 * blue;
}

function contrast(one: string, other: string): number {
  const [light = 0, dark = 0] = [luminance(one), luminance(other)].sort((a, b) => b - a);
  return (light + 0.05) / (dark + 0.05);
}

/** Name and value pairs from the board that prints every global token, two to a row. */
function boardTokens(): [string, string][] {
  const html = readFileSync(`${canvas}Tokens-Ant.dc.html`, "utf8");
  const rows = html.split("<tr").slice(2);
  return rows.flatMap((row) => {
    const cells = [...row.matchAll(/<t[dh][^>]*>([\s\S]*?)<\/t[dh]>/g)].map(([, cell = ""]) =>
      cell
        .replace(/<[^>]+>/g, "")
        .replace(/&#39;|&#x27;/g, "'")
        .trim(),
    );
    const [firstName = "", firstValue = "", secondName = "", secondValue = ""] = cells;
    return [
      [firstName, firstValue],
      [secondName, secondValue],
    ].filter((pair): pair is [string, string] => pair[0] !== "");
  });
}

describe("theme", () => {
  test("matches every global token on the board", () => {
    const expected = boardTokens();
    expect(expected.length).toBeGreaterThan(80);
    const tokens = antTheme.token as Record<string, unknown>;
    for (const [name, value] of expected) expect(String(tokens[name]), name).toBe(value);
  });

  test("the top bar is 56 on phones and 64 from 992 px", () => {
    expect(antTheme.components?.Layout?.headerHeight).toBe(56);
    expect(antThemeWide.components?.Layout?.headerHeight).toBe(64);
    expect(cssVariables).toMatch(/@media \(min-width: 992px\)\{:root\{--el-shell-top-bar:64px/);
  });

  test("text reads at 4.5 to 1 and edges at 3 to 1", () => {
    for (const [name, { text, fill, edge }] of Object.entries(tone)) {
      expect(contrast(text, fill), name).toBeGreaterThanOrEqual(4.5);
      expect(contrast(edge, color.surface), name).toBeGreaterThanOrEqual(3);
    }
    expect(contrast(color.textSecondary, color.page)).toBeGreaterThanOrEqual(4.5);
    expect(contrast(color.textMuted, color.surfaceSunk)).toBeGreaterThanOrEqual(4.5);
    expect(contrast(color.brand, color.ink)).toBeGreaterThanOrEqual(3);
  });
});

describe("the room things get on a wide screen", () => {
  const wide = cssVariables.slice(cssVariables.indexOf("@media (min-width"));
  const sheet = (path: string) => readFileSync(`${root}/${path}`, "utf8");

  test("the search takes two columns, and every filter one", () => {
    expect(wide).toContain("--el-shell-filter-columns:repeat(4,minmax(0,1fr))");
    expect(wide).toContain("--el-shell-search-span:span 2");
    const bar = sheet("features/parcels/ParcelFilterBar.module.css");
    expect(bar).toMatch(/\.row \{[^}]*grid-template-columns: var\(--el-shell-filter-columns\)/);
    expect(bar).toMatch(/\.search \{\s*grid-column: var\(--el-shell-search-span\)/);
    expect(sheet("features/parcels/ParcelFilterBar.tsx")).toContain("className={styles.search}");
  });

  test("goods stand one to a line on a phone and in even columns on a wide screen", () => {
    const goods = /\.choices \{([^}]*)\}/.exec(sheet("features/booking/Booking.module.css"))?.[1];
    expect(goods).toMatch(
      /display: grid;\s*grid-template-columns: var\(--el-shell-choice-columns\)/,
    );
    const columns = [...cssVariables.matchAll(/--el-shell-choice-columns:([^;]*)/g)];
    expect(columns.map(([, value]) => value)).toEqual(["minmax(0,1fr)", "repeat(2,minmax(0,1fr))"]);
  });
});

describe("source files outside the theme", () => {
  const sources = ["app", "components", "features", "lib"]
    .flatMap((folder) =>
      readdirSync(`${root}/${folder}`, { recursive: true, encoding: "utf8" }).map(
        (path) => `${folder}/${path}`,
      ),
    )
    .filter((path) => /\.(tsx?|css)$/.test(path) && !path.endsWith(".test.ts"))
    .map((path) => ({ path, text: readFileSync(`${root}/${path}`, "utf8") }));

  test("hold no colour or pixel literal", () => {
    const literal = /#[0-9a-f]{3,8}\b|\brgba?\(|\bhsla?\(|\b\d+(?:\.\d+)?(?:px|r?em)\b/i;
    expect(sources.length).toBeGreaterThan(40);
    expect(sources.filter(({ text }) => literal.test(text)).map(({ path }) => path)).toEqual([]);
  });

  test("use only custom properties the theme defines", () => {
    const defined = new Set(cssVariables.match(/--el-[a-z-]+/g));
    const used = sources.flatMap(({ text }) => text.match(/--el-[a-z-]+/g) ?? []);
    expect([...new Set(used)].filter((name) => !defined.has(name))).toEqual([]);
  });

  test("never set raw HTML outside the root style tag", () => {
    const raw = sources.filter(({ text }) => text.includes("dangerouslySetInnerHTML"));
    expect(raw.map(({ path }) => path)).toEqual(["app/layout.tsx"]);
  });
});
