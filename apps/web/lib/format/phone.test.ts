import { describe, expect, test } from "vitest";

import { formatPhone, phoneInField } from "./phone";

describe("a phone number people read", () => {
  test.each([
    ["+254700000412", "0700 000 412"],
    ["0700000412", "0700 000 412"],
    ["0700-000 412", "0700 000 412"],
    ["+254 110 000 412", "0110 000 412"],
    ["+254202222222", "0202 222 222"],
    ["+40712345678", "+40 712 345 678"],
    ["+256700123456", "+256 700 123 456"],
    ["+12125551234", "+1 212 555 1234"],
    [" 0712 ", "0712"],
    ["not a number", "not a number"],
    ["–", "–"],
  ])("%j is shown as %j", (text, shown) => {
    expect(formatPhone(text).replaceAll("\u00a0", " ")).toBe(shown);
  });

  test("a field shows a stored number that way, and never changes what is being typed", () => {
    expect(phoneInField("+254700000412")).toBe("0700 000 412");
    for (const typed of ["", "07", "0700 000 412", "0700000412", "+2547000004", "+254 700 "]) {
      expect(phoneInField(typed)).toBe(typed);
    }
  });
});
