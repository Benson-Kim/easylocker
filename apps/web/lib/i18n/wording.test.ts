import { describe, expect, test } from "vitest";

import { en } from "./en";
import { sw } from "./sw";

const lines = (catalogue: Readonly<Record<string, string>>) => Object.entries(catalogue);
/** Where a secret code is meant. Everywhere else the parcel's number is its tracking number. */
const ABOUT_SECRETS =
  /^(signIn|demo)\.|^book\.(phone\.hint|done\.code)$|^status\.parcel\.(AT_POINT|IN_LOCKER)\.meaning$/;

describe("one word for one thing", () => {
  test("a locker has one name in Swahili", () => {
    expect(lines(sw).filter(([, text]) => /kabati/i.test(text))).toEqual([]);
    expect(sw["destination.locker"]).toBe("Loka");
  });

  test.each([
    ["English", en, /\bcodes?\b/i],
    ["Swahili", sw, /\bmi?simbo\b/i],
  ])("in %s only a secret is called a code", (_, catalogue, code) => {
    const found = lines(catalogue).filter(
      ([key, text]) => code.test(text.replace(/\{\w+\}/g, "")) && !ABOUT_SECRETS.test(key),
    );
    expect(found).toEqual([]);
  });
});
