import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { expect, test } from "vitest";

const lockfile = JSON.parse(
  readFileSync(fileURLToPath(new URL("../../../package-lock.json", import.meta.url)), "utf8"),
) as { packages: Record<string, unknown> };

test("Ant and our style registry share one copy of the style engine", () => {
  const copies = Object.keys(lockfile.packages).filter((path) =>
    path.endsWith("node_modules/@ant-design/cssinjs"),
  );
  expect(copies).toEqual(["node_modules/@ant-design/cssinjs"]);
});
