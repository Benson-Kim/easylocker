import { describe, expect, test } from "vitest";

import { adminEn } from "./admin.en";
import { adminSw } from "./admin.sw";
import { en as ownEn } from "./en";
import { moneyEn } from "./money.en";
import { moneySw } from "./money.sw";
import { sw as ownSw } from "./sw";

const en = { ...ownEn, ...adminEn, ...moneyEn };
const sw = { ...ownSw, ...adminSw, ...moneySw };

const lines = (catalogue: Readonly<Record<string, string>>) => Object.entries(catalogue);
/** Where a secret code is meant. Everywhere else the parcel's number is its tracking number. */
const ABOUT_SECRETS =
  /^(signIn|demo|account)\.|^money\.invoice\.about$|^book\.(phone\.hint|done\.code)$|^status\.parcel\.(AT_POINT|IN_LOCKER)\.meaning$/;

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

test("nothing says a recipient did not answer, because no record of a call stands behind it", () => {
  const claims = [
    /(did not|didn.t|never) (answer|pick up|reply)|nobody (answered|was home)|not at home|no answer from/i,
    /haku(jibu|pokea simu)|hakuna aliyejibu|hakuwepo/i,
  ];
  for (const catalogue of [en, sw]) {
    const found = lines(catalogue).filter(([, text]) => claims.some((claim) => claim.test(text)));
    expect(found).toEqual([]);
  }
});

test("a promise is made in working days, with no date the browser worked out", () => {
  expect(en["register.standing.waiting.body"]).toContain(
    "We usually answer within 1 working day, and at most 2 (Monday to Friday).",
  );
  expect(en["cases.next.pickUp"]).toBe("A person replies within 1 working day (Monday to Friday).");
  expect(en["cases.next.answer"]).toBe(
    "We aim to decide within 7 days of having everything we need.",
  );
  expect(lines(en).filter(([, text]) => /90 days|by law/i.test(text))).toEqual([]);
});
