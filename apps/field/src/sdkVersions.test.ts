import { existsSync } from "node:fs";
import { createRequire } from "node:module";
import { join } from "node:path";

import { expect, test } from "vitest";

const require = createRequire(import.meta.url);
const supported = require("expo/bundledNativeModules.json") as Record<string, string>;
const app = require("../package.json") as {
  dependencies: Record<string, string>;
  devDependencies: Record<string, string>;
};

const exact = (range: string) => range.replace(/^[~^]/, "");
const pinned = Object.entries({ ...app.dependencies, ...app.devDependencies });

test("every package has the version this Expo SDK supports", () => {
  const known = pinned.filter(([name]) => name in supported);
  expect(known.map(([name]) => name)).toEqual(expect.arrayContaining(["react", "react-native"]));
  expect(Object.fromEntries(known)).toEqual(
    Object.fromEntries(known.map(([name]) => [name, exact(supported[name] ?? "")])),
  );
});

test("what is installed is what is pinned", () => {
  const installed = (name: string) => {
    for (const folder of require.resolve.paths(name) ?? []) {
      const manifest = join(folder, name, "package.json");
      if (existsSync(manifest)) return (require(manifest) as { version: string }).version;
    }
    return null;
  };
  for (const [name, version] of pinned) {
    if (!version.startsWith("file:")) expect([name, installed(name)]).toEqual([name, version]);
  }
});
