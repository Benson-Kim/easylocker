import { describe, expect, test } from "vitest";

import { formatReference, REFERENCE_ALPHABET } from "./reference";
import { createTimeFormat, formatMoney, formatTrackingNumber } from "./values";

const plain = (text: string) => text.replaceAll("\u00a0", " ");

describe("reference", () => {
  test("uses the agreed alphabet", () => {
    expect(REFERENCE_ALPHABET).toHaveLength(30);
    expect(REFERENCE_ALPHABET).not.toMatch(/[01ILOU]/);
  });

  test("shows eight characters in two groups", () => {
    expect(plain(formatReference("E7K4MQ29"))).toBe("E7K4 MQ29");
    expect(plain(formatReference("e7k4-mq29"))).toBe("E7K4 MQ29");
    expect(formatReference(formatReference("E7K4MQ29"))).toBe(formatReference("E7K4MQ29"));
  });

  test.each(["E9TR40WB", "P3HX81TC", "E7K4MQ2", "E7K4MQ299", "3f1c9a52-req"])(
    "leaves %s as it came",
    (code) => {
      expect(formatReference(code)).toBe(code);
    },
  );
});

describe("values", () => {
  test("money comes from minor units", () => {
    expect(plain(formatMoney({ minor: 25_000, currency: "KES" }))).toBe("KES 250");
    expect(plain(formatMoney({ minor: 150_050, currency: "KES" }))).toBe("KES 1,500.50");
  });

  test("tracking numbers are grouped, and anything else is untouched", () => {
    expect(plain(formatTrackingNumber("4821709355128"))).toBe("4821 7093 55128");
    expect(formatTrackingNumber("PK48217093")).toBe("PK48217093");
  });

  test("times are in the organisation's zone", () => {
    const at = Date.parse("2026-12-24T21:30:00Z");
    const nairobi = createTimeFormat("en", "Africa/Nairobi");
    expect(nairobi.time(at)).toBe("00:30");
    expect(plain(nairobi.date(at))).toBe("25 December");
    expect(plain(createTimeFormat("sw", "Africa/Nairobi").date(at))).toBe("25 Desemba");
    expect(nairobi.isSameDay(at, at - 60 * 60_000)).toBe(false);
  });
});
