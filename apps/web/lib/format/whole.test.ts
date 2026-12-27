import { describe, expect, test } from "vitest";

import { momentWords, shortId } from "../../components/staff/words";
import { noteProblem } from "../../components/staff/note";
import { dayWords } from "../../features/settings/History";
import { formatPhone, phoneInField } from "./phone";
import { formatReference } from "./reference";
import { createTimeFormat, formatMoney, formatTrackingNumber } from "./values";

const AT = Date.parse("2026-12-24T09:00:00Z");
const format = createTimeFormat("en", "Africa/Nairobi");

describe("what is read as one thing", () => {
  test.each([
    ["an amount", formatMoney({ minor: 5_000_000, currency: "KES" })],
    ["a date", format.date(AT)],
    ["a date in Swahili", createTimeFormat("sw", "Africa/Nairobi").date(AT)],
    ["a date with its year", dayWords(AT, "en")],
    ["a phone number", formatPhone("+254712345678")],
    ["a phone number abroad", formatPhone("+447911123456")],
    ["a tracking number", formatTrackingNumber("6923232124075")],
    ["the short form of an id", shortId("0f3c9a52-0000-4000-8000-000000000001")],
    ["a reference", formatReference("E7K4MQ29")],
  ])("%s has no place where a line can end", (_name, text) => {
    expect(text).not.toMatch(/[ \n-]/);
  });

  test("a day and its time may stand on two lines", () => {
    const words = momentWords(AT, format, {
      t: (_key, values) => `${values?.date}, ${values?.time}`,
    });
    expect(words).toBe("24\u00a0December, 12:00");
  });

  test("a number copied from a page can be used again", () => {
    expect(formatPhone(formatPhone("+447911123456"))).toBe(formatPhone("+447911123456"));
    expect(phoneInField("+254712345678")).toBe("0712 345 678");
    expect(noteProblem(`Call ${formatPhone("+254712345678")}`)).toBe("secret");
  });
});
