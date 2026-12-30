import { describe, expect, test } from "vitest";

import { moneyFromApi, typedAmount, typedMeasure } from "./amount";
import { startOfDay, startOfNextDay } from "./days";
import { openingHoursLines } from "./openingHours";
import { priceLineLabel } from "./parcel";

describe("amounts", () => {
  test("the API's decimals are read exactly", () => {
    expect(moneyFromApi("1050.10", "KES")).toEqual({ minor: 105_010, currency: "KES" });
    expect(moneyFromApi("0", "KES").minor).toBe(0);
    expect(() => moneyFromApi("1e3", "KES")).toThrow();
  });

  test.each([
    ["1,500", "1500"],
    [" 1 500.5 ", "1500.5"],
    ["-5", null],
    ["abc", null],
    ["1.234", null],
    ["", null],
    ["KSh 1500/=", "1500"],
    ["Kshs. 1,500/-", "1500"],
    ["KES\u00a01,500.50", "1500.50"],
    ["1,500,000 ksh", "1500000"],
    ["1500/", "1500"],
    ["1500,50", null],
    ["1,50", null],
    ["12,00", null],
    ["1,500,00", null],
    ["1.500", null],
    ["1500/50", null],
    ["KSh", null],
    ["1500 1600/=", null],
    ["1, 500", "1500"],
  ])("typed %j becomes %j", (text, amount) => {
    expect(typedAmount(text)).toBe(amount);
  });

  test("measures become whole units", () => {
    expect(typedMeasure("30,5", 10)).toBe(305);
    expect(typedMeasure("0.25", 1000)).toBe(250);
    expect(typedMeasure("0", 10)).toBeNull();
    expect(typedMeasure("30.55", 10)).toBeNull();
    expect(typedMeasure("-3", 10)).toBeNull();
  });

  test.each(["1,000", "12,500", " 2,500 "])(
    "%j could mean two weights, so it is neither",
    (text) => {
      expect(typedMeasure(text, 1000)).toBeNull();
    },
  );

  test.each([
    ["2,5", 2500],
    ["0,500", 500],
    ["1000", 1_000_000],
  ])("%j is read as one weight only", (text, grams) => {
    expect(typedMeasure(text, 1000)).toBe(grams);
  });
});

describe("days", () => {
  test("start at midnight in the organisation's zone", () => {
    expect(startOfDay("2026-12-24", "Africa/Nairobi")).toBe(Date.parse("2026-12-23T21:00:00Z"));
    expect(startOfNextDay("2026-12-31", "Africa/Nairobi")).toBe(Date.parse("2026-12-31T21:00:00Z"));
    expect(startOfNextDay("2026-03-29", "Europe/Paris")).toBe(Date.parse("2026-03-29T22:00:00Z"));
    expect(startOfDay("24/12/2026", "Africa/Nairobi")).toBeNull();
  });
});

test("days with the same hours are joined", () => {
  const day = (weekday: number, closes = "18:00:00") => ({ weekday, opens: "08:00:00", closes });
  expect(openingHoursLines([day(5, "13:00"), day(0), day(1), day(2), day(4)], "en")).toEqual([
    { days: "Monday – Wednesday", hours: "08:00–18:00" },
    { days: "Friday", hours: "08:00–18:00" },
    { days: "Saturday", hours: "08:00–13:00" },
  ]);
});

test("a charge this page has never heard of still gets a name", () => {
  expect(priceLineLabel("fuel")).toBe("price.line.unknown");
  expect(priceLineLabel("constructor")).toBe("price.line.unknown");
});

test("a night is one line although the server cuts it at midnight, and a pause is not lost", () => {
  const week = [0, 1, 2, 3, 4, 5, 6];
  const every = (...spans: [string, string][]) =>
    week.flatMap((weekday) => spans.map(([opens, closes]) => ({ weekday, opens, closes })));
  const said = (weekly: ReturnType<typeof every>) =>
    openingHoursLines(weekly, "en").map(({ days, hours }) => `${days}: ${hours}`);
  expect(said(every(["00:00:00", "02:00:00"], ["18:00:00", "00:00:00"]))).toEqual([
    "Monday – Sunday: 18:00–02:00",
  ]);
  expect(said(every(["00:00:00", "00:00:00"]))).toEqual(["Monday – Sunday: All day and night"]);
  expect(said(every(["08:00:00", "13:00:00"], ["14:00:00", "18:00:00"]))).toEqual([
    "Monday – Sunday: 08:00–13:00, 14:00–18:00",
  ]);
  expect(
    said([
      { weekday: 4, opens: "18:00:00", closes: "00:00:00" },
      { weekday: 5, opens: "00:00:00", closes: "03:00:00" },
    ]),
  ).toEqual(["Friday: 18:00–03:00"]);
});
