import { expect, test } from "vitest";

import { loadVector } from "./vectors";

test("smoke vector round-trips", () => {
  const { cases } = loadVector<{ input: string; expected: string }>("smoke");

  expect(cases.length).toBeGreaterThan(0);
  for (const { input, expected } of cases) {
    expect(input).toBe(expected);
  }
});
