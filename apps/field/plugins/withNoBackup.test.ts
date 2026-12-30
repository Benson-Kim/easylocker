import { execFileSync } from "node:child_process";
import { cpSync, mkdtempSync, readFileSync, rmSync, symlinkSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

import { afterAll, beforeAll, expect, test } from "vitest";

const APP = fileURLToPath(new URL("..", import.meta.url));
const MODULES = fileURLToPath(new URL("../../../node_modules", import.meta.url));
const MAIN = "android/app/src/main";
const DOMAINS = ["root", "file", "database", "sharedpref", "external"];

let project: string;

/** The Android project that Expo generates from the real `app.json`. */
beforeAll(() => {
  project = mkdtempSync(join(tmpdir(), "field-prebuild-"));
  for (const name of ["app.json", "package.json", "index.ts", "App.tsx", "plugins"]) {
    cpSync(join(APP, name), join(project, name), { recursive: true });
  }
  symlinkSync(MODULES, join(project, "node_modules"));
  const cli = join(MODULES, "expo/bin/cli");
  const env = { ...process.env, CI: "1", EXPO_OFFLINE: "1", EXPO_NO_TELEMETRY: "1" };
  const options = ["prebuild", "--platform", "android", "--no-install"];
  execFileSync(process.execPath, [cli, ...options], { cwd: project, env, stdio: "pipe" });
}, 120_000);

afterAll(() => rmSync(project, { recursive: true, force: true }));

function rulesNamedBy(attribute: string): string {
  const manifest = readFileSync(join(project, MAIN, "AndroidManifest.xml"), "utf8");
  const name = new RegExp(`android:${attribute}="@xml/(\\w+)"`).exec(manifest)?.[1];
  return readFileSync(join(project, MAIN, `res/xml/${name}.xml`), "utf8");
}

function requireNothingLeaves(rules: string): void {
  expect(rules).not.toContain("<include");
  for (const domain of DOMAINS) expect(rules).toContain(`<exclude domain="${domain}" path="."/>`);
}

test("backup is off, and older Android versions are told to copy nothing", () => {
  const manifest = readFileSync(join(project, MAIN, "AndroidManifest.xml"), "utf8");
  expect(manifest).toContain('android:allowBackup="false"');
  requireNothingLeaves(rulesNamedBy("fullBackupContent"));
});

test.each(["cloud-backup", "device-transfer"])("nothing leaves the phone by %s", (section) => {
  const rules = rulesNamedBy("dataExtractionRules");
  const body = new RegExp(`<${section}>([^]*)</${section}>`).exec(rules)?.[1];
  requireNothingLeaves(body ?? "");
});
