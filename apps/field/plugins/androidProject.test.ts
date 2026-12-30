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
  for (const name of ["app.json", "package.json", "index.ts", "App.tsx", "plugins", "assets"]) {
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

const manifest = () => readFileSync(join(project, MAIN, "AndroidManifest.xml"), "utf8");
const asked = () =>
  [...manifest().matchAll(/<uses-permission [^>]*android:name="([^"]+)"([^>]*)\/>/g)]
    .filter(([, , rest]) => !rest?.includes('tools:node="remove"'))
    .map(([, name]) => name?.split(".").at(-1))
    .sort();

test("the app asks for what a stop needs. It has no service, so it cannot read a position behind the screen", () => {
  expect(asked()).toEqual([
    "ACCESS_COARSE_LOCATION",
    "ACCESS_FINE_LOCATION",
    "CAMERA",
    "INTERNET",
    "MODIFY_AUDIO_SETTINGS",
    "VIBRATE",
  ]);
  for (const name of ["ACCESS_BACKGROUND_LOCATION", "RECORD_AUDIO", "READ_MEDIA_IMAGES"]) {
    expect(manifest()).toMatch(new RegExp(`permission\\.${name}" tools:node="remove"`));
  }
});

test("no part of the app may run a service that reads the position", () => {
  expect(manifest()).not.toMatch(/foregroundServiceType="[^"]*location/);
});

test("the letters are inside the app", () => {
  for (const weight of ["Regular", "Bold"]) {
    readFileSync(join(project, MAIN, `assets/fonts/AtkinsonHyperlegible-${weight}.ttf`));
  }
});
