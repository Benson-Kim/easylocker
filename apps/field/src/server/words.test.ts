import { readdirSync, readFileSync } from "node:fs";
import { join, relative } from "node:path";
import { fileURLToPath } from "node:url";

import { expect, test } from "vitest";

import { meaningOf } from "../work/words";

const APP = fileURLToPath(new URL("../..", import.meta.url));

const filesIn = (folder: string): readonly string[] =>
  readdirSync(join(APP, folder), { recursive: true, encoding: "utf8" })
    .filter((name) => /\.tsx?$/.test(name) && !/\.test\.tsx?$/.test(name))
    .map((name) => join(APP, folder, name));

const findAll = (files: readonly string[], pattern: RegExp) =>
  files.flatMap((file) =>
    readFileSync(file, "utf8")
      .split("\n")
      .flatMap((line, at) => (pattern.test(line) ? [`${relative(APP, file)}:${at + 1}`] : [])),
  );

/** The types of an answer come with its address. A cast would bring back words written by hand. */
test("no answer of the server gets a type by hand", () => {
  const asked = findAll(filesIn("src/server"), /\bbody as\b|\bresult\.body as\b/);
  expect(asked.filter((place) => !/apiClient|handInLeft/.test(place))).toEqual([]);
});

test("a made-up server speaks through what the contract types, in a way that a phone has too", () => {
  const files = ["src", "preview", "demo"].flatMap(filesIn);
  expect(findAll(files, /Response\.json\(/)).toEqual([]);
});

test("a word that nobody here was taught means what the unknown means", () => {
  const meanings = { DUE: "yes", NOT_DUE: "no" };
  const later = (word: string) => word as keyof typeof meanings;
  expect(meaningOf(meanings, "DUE", "ask")).toBe("yes");
  for (const word of ["HALF", "due", "", "toString", "__proto__"]) {
    expect(meaningOf(meanings, later(word), "ask")).toBe("ask");
  }
  expect(meaningOf(meanings, null, "ask")).toBe("ask");
});
