import { readdirSync, readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

import { expect, test } from "vitest";

const web = fileURLToPath(new URL("..", import.meta.url));
const { resolve } = createRequire(import.meta.url);

const sources = ["app", "components", "features"].flatMap((folder) =>
  readdirSync(join(web, folder), { recursive: true, encoding: "utf8" })
    .filter((file) => file.endsWith(".tsx") || file.endsWith(".ts"))
    .map((file) => readFileSync(join(web, folder, file), "utf8")),
);
const used = new Set(
  sources.flatMap((source) => source.match(/\b[A-Z]\w+(?:Outlined|Filled|TwoTone)\b/g) ?? []),
);

test("no icon brings a style element of its own, which the content policy would refuse", () => {
  const styled = [...used].filter((name) =>
    readFileSync(resolve(`@ant-design/icons-svg/lib/asn/${name}.js`), "utf8").includes('"style"'),
  );
  expect(used.size).toBeGreaterThan(30);
  expect(styled).toEqual([]);
});
