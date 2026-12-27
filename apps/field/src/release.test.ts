import { existsSync, readFileSync, statSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

import { afterEach, expect, test, vi } from "vitest";

import { notInTheApp, notInTheDemo } from "../notInTheApp.mjs";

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

/** Every file of ours that this one leads to by its imports. */
function filesFrom(start: string): ReadonlySet<string> {
  const seen = new Set<string>();
  const waiting = [join(APP, start)];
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

const filesOfTheApp = () => filesFrom("index.ts");

afterEach(() => vi.unstubAllEnvs());

test("nothing of the demo, the preview, their made-up data or the fakes is part of the app", () => {
  const files = [...filesOfTheApp()].map((file) => relative(APP, file));
  expect(files).toContain("src/rider/Root.tsx");
  expect(files).toContain("src/work/notYetAvailable.ts");
  expect(files.filter((file) => /^(preview|demo)\/|testing\/|\.test\./.test(file))).toEqual([]);
});

test.each([
  "/x/apps/field/demo/index.ts",
  "/x/apps/field/demo/server.ts",
  "/x/apps/field/preview/main.tsx",
  "/x/apps/field/preview/sample/work.ts",
  "/x/apps/field/src/offline/testing/fakes.ts",
  "/x/apps/field/src/release.test.ts",
  "C:\\x\\apps\\field\\preview\\main.tsx",
])("Metro is told that it cannot open %s", (file) => {
  expect(notInTheApp.test(file)).toBe(true);
});

test("Metro uses that rule, and it does not hide the app itself", () => {
  expect(readFileSync(join(APP, "metro.config.mjs"), "utf8")).toContain(
    "isDemo ? notInTheDemo : notInTheApp",
  );
  for (const file of filesOfTheApp()) expect([file, notInTheApp.test(file)]).toEqual([file, false]);
});

test("the demo starts from its own file and cannot open the way into the real app", () => {
  const files = [...filesFrom("demo/index.ts")];
  const names = files.map((file) => relative(APP, file));
  expect(names).toContain("src/rider/Root.tsx");
  expect(names).toContain("src/phone/expo/expoPhone.tsx");
  expect(names).not.toContain("App.tsx");
  expect(files.filter((file) => notInTheDemo.test(file))).toEqual([]);
  expect(notInTheDemo.test("/x/apps/field/index.ts")).toBe(true);
  expect(notInTheDemo.test("/x/apps/field/preview/main.tsx")).toBe(true);
  expect(notInTheDemo.test("/x/apps/field/preview/sample")).toBe(false);
  expect(names.filter((name) => /apiClient|httpSyncTransport/.test(name))).toHaveLength(2);
});

const { expo } = JSON.parse(readFileSync(join(APP, "app.json"), "utf8")) as {
  expo: { name: string; android: { package: string; blockedPermissions: string[] } };
};

async function configured(variant: string | undefined) {
  vi.stubEnv("FIELD_VARIANT", variant);
  vi.resetModules();
  const { default: configure } = await import("../app.config.mjs");
  return configure({ config: expo });
}

test("a build is the real app unless it is asked for the demo by name", async () => {
  expect(await configured(undefined)).toEqual(expo);
  expect(await configured("")).toEqual(expo);
  await expect(configured("Demo")).rejects.toThrow("no variant called Demo");
});

test("the demo has its own name and id, and may not use the network", async () => {
  const demo = await configured("demo");
  expect(demo.name).toBe("EasyLocker Field DEMO");
  expect(demo.android.package).toBe("ke.easylocker.field.demo");
  expect(demo.android.blockedPermissions).toContain("android.permission.INTERNET");
});

/**
 * The package that keeps codes out of screenshots registers with Android 14 as soon as it loads.
 * Without its permission the app stops while it opens, on every phone from that version on.
 */
test("no permission is taken away that the app cannot open without", () => {
  expect(expo.android.blockedPermissions).not.toContain("android.permission.DETECT_SCREEN_CAPTURE");
});

test("the browser's packages are for development only", () => {
  const { dependencies } = JSON.parse(readFileSync(join(APP, "package.json"), "utf8")) as {
    dependencies: Record<string, string>;
  };
  for (const name of ["react-native-web", "react-dom", "vite", "happy-dom"]) {
    expect(dependencies).not.toHaveProperty(name);
  }
});
