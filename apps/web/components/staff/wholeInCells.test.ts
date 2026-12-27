import { readFileSync } from "node:fs";

import { expect, test } from "vitest";

const css = readFileSync(new URL("./Staff.module.css", import.meta.url), "utf8");
const rule = (selector: RegExp) => selector.exec(css)?.[1] ?? "";

test("a column never gets narrower than a date or a number in it", () => {
  const cells = rule(/\.versus th,\s*\.versus td \{([^}]*)\}/);
  expect(cells).toContain("overflow-wrap: break-word");
  expect(cells).not.toContain("anywhere");
});

test("the narrow column goes below when a comparison would not fit beside it", () => {
  expect(rule(/\.columns \{([^}]*)\}/)).toContain("var(--el-shell-row) wrap");
  expect(rule(/\n\.main \{([^}]*)\}/)).toContain("var(--el-shell-main-basis)");
});
