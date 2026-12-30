import { expect, test } from "vitest";

import { messages } from "./messages";
import { counted, timesIn, translator } from "./translate";

const namesIn = (text: string) => [...text.matchAll(/\{(\w+)\}/g)].map(([, name]) => name).sort();
const all = Object.entries(messages);

test("both languages say everything, with the same values in it", () => {
  for (const [key, { en, sw }] of all) {
    expect([key, sw.trim() !== ""]).toEqual([key, true]);
    expect([key, namesIn(sw)]).toEqual([key, namesIn(en)]);
  }
});

test("a counted message has a word for one and for many", () => {
  for (const [key] of all) {
    if (key.endsWith(".one")) expect(messages).toHaveProperty([key.replace(/one$/, "other")]);
  }
});

test("nothing promises what the server does not do, and nothing says which part was wrong", () => {
  const words = all.map(([, { en }]) => en).join("\n");
  expect(words).not.toMatch(/does not count|not a failed try|mark(ed)? as paid|wrong digits/i);
  expect(words).not.toMatch(/\[[a-z ]+\]/i);
});

test("a time that is not from today says its day, also just after midnight", () => {
  const midnight = Date.UTC(2026, 11, 24, 21);
  const { said } = timesIn("en");
  expect(said(midnight - 60_000, midnight - 30_000)).toBe("23:59");
  expect(said(midnight - 60_000, midnight + 60_000)).toBe("yesterday, 23:59");
  expect(said(midnight - 60_000, midnight + 86_400_000)).toBe("24 December, 23:59");
  expect(timesIn("sw").said(midnight - 60_000, midnight + 86_400_000)).toBe("24 Desemba, 23:59");
});

test("lengths and counts are said in words", () => {
  const t = translator("en");
  expect(timesIn("en").length(6 * 3_600_000 + 14 * 60_000)).toBe("6 h 14 min");
  expect(timesIn("en").length(-5)).toBe("0 min");
  expect(counted(t, "hold.count", 1)).toBe("1 parcel with you");
  expect(counted(t, "hold.count", 0)).toBe("0 parcels with you");
});
