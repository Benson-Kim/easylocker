import { existsSync, readFileSync, statSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

import { expect, test } from "vitest";

import { notInTheApp } from "../notInTheApp.mjs";

const APP = fileURLToPath(new URL("..", import.meta.url));

const IMPORT = /(?:from|import|require\()\s*\(?["'](\.{1,2}\/[^"']+)["']/g;

function fileOf(from: string, path: string): string | null {
  const base = join(dirname(from), path);
  const tries = [
    base,
    `${base}.ts`,
    `${base}.tsx`,
    join(base, "index.ts"),
    join(base, "index.tsx"),
  ];
  return tries.find((name) => existsSync(name) && statSync(name).isFile()) ?? null;
}

/** Every file of ours that starts with `index.ts` and follows its imports. */
function filesOfTheApp(): ReadonlySet<string> {
  const seen = new Set<string>();
  const waiting = [join(APP, "index.ts")];
  for (let file = waiting.pop(); file !== undefined; file = waiting.pop()) {
    if (seen.has(file)) continue;
    seen.add(file);
    if (!/\.tsx?$/.test(file)) continue;
    for (const [, path = ""] of readFileSync(file, "utf8").matchAll(IMPORT)) {
      const next = fileOf(file, path);
      expect([relative(APP, file), path, next !== null]).toEqual([relative(APP, file), path, true]);
      if (next !== null) waiting.push(next);
    }
  }
  return seen;
}

test("nothing of the preview, its made-up data or the fakes is part of the app", () => {
  const files = [...filesOfTheApp()].map((file) => relative(APP, file));
  expect(files).toContain("src/rider/Root.tsx");
  expect(files).toContain("src/work/notYetAvailable.ts");
  expect(files.filter((file) => /^preview\/|testing\/|\.test\./.test(file))).toEqual([]);
});

test.each([
  "/x/apps/field/preview/main.tsx",
  "/x/apps/field/preview/sample/work.ts",
  "/x/apps/field/src/offline/testing/fakes.ts",
  "/x/apps/field/src/release.test.ts",
  "C:\\x\\apps\\field\\preview\\main.tsx",
])("Metro is told that it cannot open %s", (file) => {
  expect(notInTheApp.test(file)).toBe(true);
});

test("Metro uses that rule, and it does not hide the app itself", () => {
  expect(readFileSync(join(APP, "metro.config.mjs"), "utf8")).toContain("notInTheApp].flat()");
  for (const file of filesOfTheApp()) expect([file, notInTheApp.test(file)]).toEqual([file, false]);
});

test("the browser's packages are for development only", () => {
  const { dependencies } = JSON.parse(readFileSync(join(APP, "package.json"), "utf8")) as {
    dependencies: Record<string, string>;
  };
  for (const name of ["react-native-web", "react-dom", "vite", "happy-dom"]) {
    expect(dependencies).not.toHaveProperty(name);
  }
});
