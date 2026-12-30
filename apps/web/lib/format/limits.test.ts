import { expect, test } from "vitest";

import { excess, isTooLong } from "./limits";

test("counts characters as the server does, and not the space around them", () => {
  expect(excess("a".repeat(12), 10)).toBe(2);
  expect(excess(`  ${"a".repeat(10)}  `, 10)).toBe(0);
  expect(excess("\u{1F600}".repeat(10), 10)).toBe(0);
  expect(isTooLong("a".repeat(11), 10)).toBe(true);
});
